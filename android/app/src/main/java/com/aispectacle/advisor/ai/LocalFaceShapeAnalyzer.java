package com.aispectacle.advisor.ai;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Offline Android port of GeometricFaceShapeAnalyzer from ai/face_shape/classifier.py.
 * Runs locally on facial measurements without any network calls.
 */
public class LocalFaceShapeAnalyzer {

    public static class Result {
        public final String primaryShape;
        public final String secondaryShape;
        public final double confidence;
        public final Map<String, Double> scores;

        public Result(String primaryShape, String secondaryShape, double confidence, Map<String, Double> scores) {
            this.primaryShape = primaryShape;
            this.secondaryShape = secondaryShape;
            this.confidence = confidence;
            this.scores = scores;
        }
    }

    public static Result classifyFromRatios(
            double faceLength,
            double cheekboneWidth,
            double foreheadWidth,
            double jawWidth
    ) {
        double cb = Math.max(cheekboneWidth, 0.001);
        double elongation = faceLength / cb;
        double foreheadToCheek = foreheadWidth / cb;
        double jawToCheek = jawWidth / cb;

        Map<String, Double> scores = new HashMap<>();

        // ROUND
        double roundLen = gauss(elongation, 1.15, 0.12);
        double roundJaw = gauss(jawToCheek, 0.82, 0.10);
        scores.put("ROUND", 0.55 * roundLen + 0.45 * roundJaw);

        // OVAL
        double ovalLen = gauss(elongation, 1.42, 0.12);
        double ovalJaw = gauss(jawToCheek, 0.74, 0.08);
        double ovalForehead = gauss(foreheadToCheek, 0.84, 0.08);
        scores.put("OVAL", 0.40 * ovalLen + 0.35 * ovalJaw + 0.25 * ovalForehead);

        // SQUARE
        double sqLen = gauss(elongation, 1.18, 0.12);
        double sqJaw = gauss(jawToCheek, 0.92, 0.08);
        double sqForehead = gauss(foreheadToCheek, 0.90, 0.08);
        scores.put("SQUARE", 0.35 * sqLen + 0.45 * sqJaw + 0.20 * sqForehead);

        // RECTANGLE
        double rectLen = 1.0 / (1.0 + Math.exp(-6.0 * (elongation - 1.50)));
        double rectJaw = gauss(jawToCheek, 0.86, 0.10);
        scores.put("RECTANGLE", 0.60 * rectLen + 0.40 * rectJaw);

        // HEART
        double heartFh = 1.0 / (1.0 + Math.exp(-8.0 * (foreheadToCheek - 0.85)));
        double heartJaw = 1.0 / (1.0 + Math.exp(8.0 * (jawToCheek - 0.72)));
        scores.put("HEART", 0.50 * heartFh + 0.50 * heartJaw);

        // DIAMOND
        double diaCheek = gauss(foreheadToCheek, 0.72, 0.08);
        double diaJaw = gauss(jawToCheek, 0.68, 0.08);
        scores.put("DIAMOND", 0.50 * diaCheek + 0.50 * diaJaw);

        // TRIANGLE
        double triJaw = 1.0 / (1.0 + Math.exp(-8.0 * (jawToCheek - 0.88)));
        double triFh = 1.0 / (1.0 + Math.exp(8.0 * (foreheadToCheek - 0.78)));
        scores.put("TRIANGLE", 0.55 * triJaw + 0.45 * triFh);

        List<Map.Entry<String, Double>> ranked = new ArrayList<>(scores.entrySet());
        Collections.sort(ranked, Comparator.comparingDouble((Map.Entry<String, Double> e) -> e.getValue()).reversed());

        String primary = ranked.get(0).getKey();
        double confidence = Math.min(0.98, Math.max(0.25, ranked.get(0).getValue()));
        String secondary = ranked.size() > 1 ? ranked.get(1).getKey() : primary;
        return new Result(primary, secondary, confidence, scores);
    }

    private static double gauss(double x, double mean, double sigma) {
        double d = x - mean;
        return Math.exp(-(d * d) / (2.0 * sigma * sigma));
    }
}
