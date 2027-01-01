package com.aispectacle.advisor.ai;

import org.junit.Test;

import java.nio.file.Files;
import java.nio.file.Paths;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

public class OfflineAiUnitTest {

    @Test
    public void testLocalFaceShapeAnalyzerOvalAndRound() {
        LocalFaceShapeAnalyzer.Result oval = LocalFaceShapeAnalyzer.classifyFromRatios(1.42, 1.0, 0.84, 0.74);
        assertEquals("OVAL", oval.primaryShape);
        assertTrue(oval.confidence > 0.75);

        LocalFaceShapeAnalyzer.Result round = LocalFaceShapeAnalyzer.classifyFromRatios(1.15, 1.0, 0.82, 0.82);
        assertEquals("ROUND", round.primaryShape);
        assertTrue(round.confidence > 0.75);
    }

    @Test
    public void testExportedForestModelLoadsAndPredicts() throws Exception {
        String json = new String(Files.readAllBytes(
                Paths.get("src/main/assets/models/frame_shape_forest.json")
        ));
        FrameShapeForestModel model = FrameShapeForestModel.loadFromJson(json);
        assertEquals(27, model.getFeatureCount());
        assertEquals(360, model.getNumTrees());

        float[] dummy = new float[27];
        dummy[0] = 1.15f; // aspect
        dummy[1] = 0.82f; // circularity
        dummy[2] = 0.82f; // extent
        dummy[5] = 0.036f; // ellipseRmse
        dummy[8] = 0.44f; // straightFraction
        dummy[9] = 8.0f; // cornerPeaks
        FrameShapeForestModel.Result res = model.predict(dummy);
        assertNotNull(res.primaryShape);
        assertTrue(res.confidence > 0.0);
        assertEquals(3, res.topPredictions.size());
    }

    @Test
    public void testRecommendationEngineOfflineScoring() throws Exception {
        String json = new String(Files.readAllBytes(
                Paths.get("src/main/assets/models/recommendation_rules.json")
        ));
        LocalRecommendationEngine engine = LocalRecommendationEngine.loadFromJson(json);
        double preferred = engine.scoreFrameCompatibility("ROUND", "COOL", "Geometric", "Black");
        double avoided = engine.scoreFrameCompatibility("ROUND", "COOL", "Round", "Gold");
        assertTrue(preferred > avoided);
    }
}
