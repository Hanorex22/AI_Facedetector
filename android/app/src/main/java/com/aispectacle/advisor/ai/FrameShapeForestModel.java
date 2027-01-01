package com.aispectacle.advisor.ai;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * Offline decision-forest inference engine for spectacle Frame Shape classification.
 * Loads the lossless RandomForest + ExtraTrees export from assets/models/frame_shape_forest.json
 * and executes all tree traversals locally on-device with zero network dependencies.
 */
public class FrameShapeForestModel {

    public static final String ASSET_PATH = "models/frame_shape_forest.json";

    public static class Prediction {
        public final String shape;
        public final double probability;

        public Prediction(String shape, double probability) {
            this.shape = shape;
            this.probability = probability;
        }
    }

    public static class Result {
        public final String primaryShape;
        public final double confidence;
        public final List<Prediction> topPredictions;
        public final int numTrees;

        public Result(String primaryShape, double confidence, List<Prediction> topPredictions, int numTrees) {
            this.primaryShape = primaryShape;
            this.confidence = confidence;
            this.topPredictions = topPredictions;
            this.numTrees = numTrees;
        }
    }

    private static class TreeNodeData {
        final int[] feature;
        final double[] threshold;
        final int[] left;
        final int[] right;
        final float[][] values;

        TreeNodeData(int[] feature, double[] threshold, int[] left, int[] right, float[][] values) {
            this.feature = feature;
            this.threshold = threshold;
            this.left = left;
            this.right = right;
            this.values = values;
        }
    }

    private final List<String> classes;
    private final List<String> featureKeys;
    private final List<TreeNodeData> trees;

    private FrameShapeForestModel(List<String> classes, List<String> featureKeys, List<TreeNodeData> trees) {
        this.classes = classes;
        this.featureKeys = featureKeys;
        this.trees = trees;
    }

    public static FrameShapeForestModel loadFromAssets(Context context) throws Exception {
        String json = readAssetText(context, ASSET_PATH);
        return loadFromJson(json);
    }

    public static FrameShapeForestModel loadFromJson(String json) throws Exception {
        JSONObject root = new JSONObject(json);
        JSONArray clsArr = root.getJSONArray("classes");
        List<String> classes = new ArrayList<>(clsArr.length());
        for (int i = 0; i < clsArr.length(); i++) {
            classes.add(clsArr.getString(i));
        }

        JSONArray fkArr = root.getJSONArray("featureKeys");
        List<String> featureKeys = new ArrayList<>(fkArr.length());
        for (int i = 0; i < fkArr.length(); i++) {
            featureKeys.add(fkArr.getString(i));
        }

        JSONArray treesArr = root.getJSONArray("trees");
        List<TreeNodeData> trees = new ArrayList<>(treesArr.length());
        for (int t = 0; t < treesArr.length(); t++) {
            JSONObject obj = treesArr.getJSONObject(t);
            JSONArray fArr = obj.getJSONArray("feature");
            JSONArray thArr = obj.getJSONArray("threshold");
            JSONArray lArr = obj.getJSONArray("children_left");
            JSONArray rArr = obj.getJSONArray("children_right");
            JSONArray vArr = obj.getJSONArray("value");

            int n = fArr.length();
            int[] feature = new int[n];
            double[] threshold = new double[n];
            int[] left = new int[n];
            int[] right = new int[n];
            float[][] values = new float[n][];

            for (int i = 0; i < n; i++) {
                feature[i] = fArr.getInt(i);
                threshold[i] = thArr.getDouble(i);
                left[i] = lArr.getInt(i);
                right[i] = rArr.getInt(i);
                if (left[i] == -1) {
                    JSONArray row = vArr.getJSONArray(i);
                    float[] probs = new float[row.length()];
                    for (int c = 0; c < row.length(); c++) {
                        probs[c] = (float) row.getDouble(c);
                    }
                    values[i] = probs;
                }
            }
            trees.add(new TreeNodeData(feature, threshold, left, right, values));
        }
        return new FrameShapeForestModel(classes, featureKeys, trees);
    }

    public int getFeatureCount() {
        return featureKeys.size();
    }

    public int getNumTrees() {
        return trees.size();
    }

    public Result predict(float[] features) {
        if (features == null || features.length != featureKeys.size()) {
            throw new IllegalArgumentException("Expected " + featureKeys.size() + " features.");
        }
        int numClasses = classes.size();
        double[] avgProbs = new double[numClasses];

        for (TreeNodeData tree : trees) {
            int node = 0;
            while (tree.left[node] != -1) {
                int fIdx = tree.feature[node];
                if (features[fIdx] <= tree.threshold[node]) {
                    node = tree.left[node];
                } else {
                    node = tree.right[node];
                }
            }
            float[] leaf = tree.values[node];
            for (int c = 0; c < numClasses; c++) {
                avgProbs[c] += leaf[c];
            }
        }

        double inv = 1.0 / Math.max(1, trees.size());
        List<Prediction> ranked = new ArrayList<>(numClasses);
        for (int c = 0; c < numClasses; c++) {
            ranked.add(new Prediction(classes.get(c), avgProbs[c] * inv));
        }
        Collections.sort(ranked, Comparator.comparingDouble((Prediction p) -> p.probability).reversed());

        Prediction top = ranked.get(0);
        List<Prediction> top3 = ranked.subList(0, Math.min(3, ranked.size()));
        return new Result(top.shape, top.probability, top3, trees.size());
    }

    private static String readAssetText(Context context, String path) throws IOException {
        try (InputStream is = context.getAssets().open(path);
             ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int len;
            while ((len = is.read(buf)) != -1) {
                out.write(buf, 0, len);
            }
            return out.toString(StandardCharsets.UTF_8.name());
        }
    }
}
