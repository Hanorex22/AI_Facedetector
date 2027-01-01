package com.aispectacle.advisor.ai;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Coordinates local, offline Android AI model loading and inference on a background thread
 * so the UI thread is never blocked.
 */
public class OfflineAiManager {

    private final Context appContext;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();

    private volatile FrameShapeForestModel forestModel;
    private volatile LocalRecommendationEngine recommendationEngine;
    private volatile boolean initialized = false;
    private volatile String lastError = null;
    private volatile boolean faceLandmarkerTaskPresent = false;

    public OfflineAiManager(Context context) {
        this.appContext = context.getApplicationContext();
    }

    public void initializeAsync() {
        executor.execute(() -> {
            try {
                forestModel = FrameShapeForestModel.loadFromAssets(appContext);
                recommendationEngine = LocalRecommendationEngine.loadFromAssets(appContext);
                faceLandmarkerTaskPresent = assetExists("models/face_landmarker.task");
                lastError = null;
                initialized = true;
            } catch (Exception ex) {
                lastError = ex.getMessage();
                initialized = false;
            }
        });
    }

    public String getStatusJson() {
        JSONObject obj = new JSONObject();
        try {
            obj.put("initialized", initialized);
            obj.put("frameShapeForestLoaded", forestModel != null);
            obj.put("frameShapeTrees", forestModel != null ? forestModel.getNumTrees() : 0);
            obj.put("recommendationRulesLoaded", recommendationEngine != null);
            obj.put("faceLandmarkerTaskBundled", faceLandmarkerTaskPresent);
            obj.put("lastError", lastError != null ? lastError : JSONObject.NULL);
        } catch (Exception ignored) {
        }
        return obj.toString();
    }

    public String predictFrameShapeJson(String featuresJsonArray) {
        JSONObject out = new JSONObject();
        try {
            if (forestModel == null) {
                forestModel = FrameShapeForestModel.loadFromAssets(appContext);
            }
            JSONArray arr = new JSONArray(featuresJsonArray);
            float[] vec = new float[arr.length()];
            for (int i = 0; i < arr.length(); i++) {
                vec[i] = (float) arr.getDouble(i);
            }
            FrameShapeForestModel.Result res = forestModel.predict(vec);
            out.put("success", true);
            out.put("detectedFrameShape", res.primaryShape);
            out.put("confidence", Math.round(res.confidence * 100.0) / 100.0);
            out.put("numTrees", res.numTrees);
            JSONArray topArr = new JSONArray();
            for (FrameShapeForestModel.Prediction p : res.topPredictions) {
                JSONObject pObj = new JSONObject();
                pObj.put("shape", p.shape);
                pObj.put("probability", Math.round(p.probability * 1000.0) / 1000.0);
                topArr.put(pObj);
            }
            out.put("topPredictions", topArr);
        } catch (Exception ex) {
            try {
                out.put("success", false);
                out.put("error", ex.getMessage());
            } catch (Exception ignored) {
            }
        }
        return out.toString();
    }

    public String classifyFaceShapeJson(double faceLength, double cheekWidth, double foreheadWidth, double jawWidth) {
        JSONObject out = new JSONObject();
        try {
            LocalFaceShapeAnalyzer.Result res = LocalFaceShapeAnalyzer.classifyFromRatios(
                    faceLength, cheekWidth, foreheadWidth, jawWidth
            );
            out.put("success", true);
            out.put("primaryShape", res.primaryShape);
            out.put("secondaryShape", res.secondaryShape);
            out.put("confidence", Math.round(res.confidence * 100.0) / 100.0);
        } catch (Exception ex) {
            try {
                out.put("success", false);
                out.put("error", ex.getMessage());
            } catch (Exception ignored) {
            }
        }
        return out.toString();
    }

    public void shutdown() {
        executor.shutdownNow();
    }

    private boolean assetExists(String path) {
        try {
            appContext.getAssets().open(path).close();
            return true;
        } catch (Exception e) {
            return false;
        }
    }
}
