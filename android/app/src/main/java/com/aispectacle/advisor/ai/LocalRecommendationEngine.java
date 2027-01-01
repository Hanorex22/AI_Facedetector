package com.aispectacle.advisor.ai;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * Offline recommendation compatibility scorer backed by
 * assets/models/recommendation_rules.json (exported from ai/recommendation/knowledge_base.py).
 */
public class LocalRecommendationEngine {

    public static final String ASSET_PATH = "models/recommendation_rules.json";

    private final JSONObject rulesRoot;

    private LocalRecommendationEngine(JSONObject rulesRoot) {
        this.rulesRoot = rulesRoot;
    }

    public static LocalRecommendationEngine loadFromAssets(Context context) throws Exception {
        String json = readAssetText(context, ASSET_PATH);
        return new LocalRecommendationEngine(new JSONObject(json));
    }

    public static LocalRecommendationEngine loadFromJson(String json) throws Exception {
        return new LocalRecommendationEngine(new JSONObject(json));
    }

    public double scoreFrameCompatibility(String faceShape, String undertone, String frameShape, String frameColor) {
        String fs = faceShape == null ? "OVAL" : faceShape.toUpperCase(Locale.US);
        String ut = undertone == null ? "NEUTRAL" : undertone.toUpperCase(Locale.US);
        String shape = frameShape == null ? "" : frameShape.trim().toLowerCase(Locale.US);
        String color = frameColor == null ? "" : frameColor.trim().toLowerCase(Locale.US);

        double shapeScore = 0.65;
        JSONObject faceRules = rulesRoot.optJSONObject("faceShapeRules");
        if (faceRules != null && faceRules.has(fs)) {
            JSONObject rule = faceRules.optJSONObject(fs);
            if (rule != null) {
                if (containsIgnoreCase(rule.optJSONArray("preferred"), shape)) {
                    shapeScore = 0.96;
                } else if (containsIgnoreCase(rule.optJSONArray("acceptable"), shape)) {
                    shapeScore = 0.78;
                } else if (containsIgnoreCase(rule.optJSONArray("avoid"), shape)) {
                    shapeScore = 0.35;
                }
            }
        }

        double colorScore = 0.70;
        JSONObject colorRules = rulesRoot.optJSONObject("undertoneColorRules");
        if (colorRules != null && colorRules.has(ut)) {
            JSONObject cRule = colorRules.optJSONObject(ut);
            if (cRule != null) {
                if (containsSubstring(cRule.optJSONArray("preferred"), color)) {
                    colorScore = 0.94;
                } else if (containsSubstring(cRule.optJSONArray("avoid"), color)) {
                    colorScore = 0.42;
                }
            }
        }

        return Math.round((0.72 * shapeScore + 0.28 * colorScore) * 100.0) / 100.0;
    }

    private static boolean containsIgnoreCase(JSONArray arr, String target) {
        if (arr == null || target.isEmpty()) return false;
        for (int i = 0; i < arr.length(); i++) {
            if (arr.optString(i, "").trim().equalsIgnoreCase(target)) {
                return true;
            }
        }
        return false;
    }

    private static boolean containsSubstring(JSONArray arr, String target) {
        if (arr == null || target.isEmpty()) return false;
        for (int i = 0; i < arr.length(); i++) {
            String item = arr.optString(i, "").trim().toLowerCase(Locale.US);
            if (!item.isEmpty() && (target.contains(item) || item.contains(target))) {
                return true;
            }
        }
        return false;
    }

    private static String readAssetText(Context context, String path) throws IOException {
        try (InputStream is = context.getAssets().open(path);
             ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[4096];
            int len;
            while ((len = is.read(buf)) != -1) {
                out.write(buf, 0, len);
            }
            return out.toString(StandardCharsets.UTF_8.name());
        }
    }
}
