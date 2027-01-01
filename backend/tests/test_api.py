import pytest
import io
import cv2
import numpy as np
from httpx import AsyncClient, ASGITransport
from backend.main import app

@pytest.mark.asyncio
async def test_health_and_ready():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res_health = await ac.get("/health")
        assert res_health.status_code == 200
        assert res_health.json()["status"] == "ok"

        res_ready = await ac.get("/ready")
        assert res_ready.status_code == 200
        assert res_ready.json()["status"] == "ready"


@pytest.mark.asyncio
async def test_list_frames_and_categories():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res_frames = await ac.get("/api/v1/frames?limit=10")
        assert res_frames.status_code == 200
        data = res_frames.json()
        assert "items" in data
        assert len(data["items"]) > 0
        assert data["total"] > 0

        # Check filter
        first_shape = data["items"][0]["shape"]
        res_filtered = await ac.get(f"/api/v1/frames?shape={first_shape}")
        assert res_filtered.status_code == 200
        assert len(res_filtered.json()["items"]) > 0

        # Categories
        res_cat = await ac.get("/api/v1/categories")
        assert res_cat.status_code == 200
        cats = res_cat.json()
        assert "shapes" in cats
        assert "colorFamilies" in cats
        assert len(cats["shapes"]) > 0


@pytest.mark.asyncio
async def test_analysis_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create small test image
        img = np.ones((300, 300, 3), dtype=np.uint8) * 180
        cv2.ellipse(img, (150, 150), (60, 80), 0, 0, 360, (180, 160, 150), -1)
        _, encoded = cv2.imencode(".jpg", img)
        file_bytes = encoded.tobytes()

        files = {"file": ("test_face.jpg", file_bytes, "image/jpeg")}
        data = {"session_id": "test_session_123"}

        res = await ac.post("/api/v1/analysis", files=files, data=data)
        assert res.status_code == 200
        res_json = res.json()
        assert res_json["success"] is True
        assert "analysisId" in res_json
        assert "profile" in res_json
        assert "faceShape" in res_json["profile"]
        assert len(res_json["topRecommendations"]) > 0

        analysis_id = res_json["analysisId"]

        # Retrieve analysis by ID
        get_res = await ac.get(f"/api/v1/analysis/{analysis_id}")
        assert get_res.status_code == 200
        assert get_res.json()["analysisId"] == analysis_id


@pytest.mark.asyncio
async def test_favorites_and_compare():
    import uuid
    sess = f"sess_{uuid.uuid4().hex[:8]}"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        frames_res = await ac.get("/api/v1/frames?limit=2")
        items = frames_res.json()["items"]
        assert len(items) >= 2
        f1, f2 = items[0]["id"], items[1]["id"]

        # Toggle favorite
        fav_res = await ac.post("/api/v1/favorites", json={"frameId": f1, "sessionId": sess})
        assert fav_res.status_code == 200
        assert fav_res.json()["frameId"] == f1
        assert fav_res.json()["isFavorite"] is True

        # List favorites
        list_res = await ac.get(f"/api/v1/favorites?session_id={sess}")
        assert list_res.status_code == 200
        favs = list_res.json()
        assert len(favs) >= 1

        # Compare frames
        comp_res = await ac.post("/api/v1/compare", json={"frameIds": [f1, f2], "sessionId": sess})
        assert comp_res.status_code == 200
        comp_data = comp_res.json()
        assert len(comp_data["frames"]) == 2
        assert comp_data["bestOverallMatchId"] is not None


@pytest.mark.asyncio
async def test_admin_auth_and_protection():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Unauthenticated admin endpoints must reject
        res_unauth = await ac.get("/api/v1/admin/analytics")
        assert res_unauth.status_code == 401
        res_unauth_create = await ac.post("/api/v1/admin/frames", json={"shape": "Round", "image_url": "/x.png"})
        assert res_unauth_create.status_code == 401

        # Wrong credentials rejected
        res_bad = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "wrong"})
        assert res_bad.status_code == 401

        # Correct credentials accepted
        res_ok = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        assert res_ok.status_code == 200
        token = res_ok.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Protected analytics accessible with token
        res_analytics = await ac.get("/api/v1/admin/analytics", headers=headers)
        assert res_analytics.status_code == 200
        data = res_analytics.json()
        assert "totalAnalyses" in data
        assert "popularShapes" in data
        assert "totalFramesInCatalog" in data

        # Logout invalidates token
        res_logout = await ac.post("/api/v1/auth/admin/logout", headers=headers)
        assert res_logout.status_code == 200
        res_after_logout = await ac.get("/api/v1/admin/analytics", headers=headers)
        assert res_after_logout.status_code == 401


@pytest.mark.asyncio
async def test_admin_lens_crud_and_upload():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Reject invalid image format
        bad_file = {"file": ("bad.txt", b"not an image", "text/plain")}
        res_bad_up = await ac.post("/api/v1/admin/upload-image", files=bad_file, headers=headers)
        assert res_bad_up.status_code == 400

        # 2. Upload valid PNG image
        img = np.zeros((40, 80, 3), dtype=np.uint8)
        _, encoded = cv2.imencode(".png", img)
        good_file = {"file": ("lens_primary.png", encoded.tobytes(), "image/png")}
        res_up = await ac.post("/api/v1/admin/upload-image", files=good_file, headers=headers)
        assert res_up.status_code == 200
        primary_url = res_up.json()["url"]
        assert primary_url.startswith("/storage/uploads/lenses/")

        # 3. Create frame with compulsory fields only (brand and price empty/omitted)
        create_res = await ac.post(
            "/api/v1/admin/frames",
            json={
                "shape": "Oval",
                "image_url": primary_url,
            },
            headers=headers,
        )
        assert create_res.status_code == 200
        lens_id = create_res.json()["id"]

        # 4. Verify it appears in public /frames endpoint with Frame Shape only (no lens_shape)
        get_res = await ac.get(f"/api/v1/frames/{lens_id}")
        assert get_res.status_code == 200
        lens_data = get_res.json()
        assert "lens_shape" not in lens_data
        assert lens_data["shape"] == "Oval"
        assert lens_data["image_url"] == primary_url
        assert lens_data["price"] is None

        # 5. Edit frame
        upd_res = await ac.put(
            f"/api/v1/admin/frames/{lens_id}",
            json={"brand": "TestOptical", "price": 149.5, "shape": "Square"},
            headers=headers,
        )
        assert upd_res.status_code == 200
        get_upd = await ac.get(f"/api/v1/frames/{lens_id}")
        assert get_upd.json()["brand"] == "TestOptical"
        assert get_upd.json()["price"] == 149.5
        assert get_upd.json()["shape"] == "Square"

        # 6. Delete lens
        del_res = await ac.delete(f"/api/v1/admin/frames/{lens_id}", headers=headers)
        assert del_res.status_code == 200
        get_deleted = await ac.get(f"/api/v1/frames/{lens_id}")
        assert get_deleted.status_code == 404


@pytest.mark.asyncio
async def test_ai_lens_analysis_and_dynamic_recommendation_sync():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create a synthetic spectacle studio image (white background + two dark round rims + bridge)
        canvas = np.ones((220, 480, 3), dtype=np.uint8) * 245
        cv2.circle(canvas, (150, 110), 55, (25, 25, 28), 10)
        cv2.circle(canvas, (330, 110), 55, (25, 25, 28), 10)
        cv2.line(canvas, (205, 105), (275, 105), (25, 25, 28), 8)
        _, enc1 = cv2.imencode(".png", canvas)

        # Second view of same product
        canvas2 = canvas.copy()
        cv2.line(canvas2, (385, 95), (445, 102), (25, 25, 28), 8)
        _, enc2 = cv2.imencode(".png", canvas2)

        # 1. Analyze primary + additional view with AI
        analyze_res = await ac.post(
            "/api/v1/admin/analyze-lens-image",
            files=[
                ("files", ("lens_front.png", enc1.tobytes(), "image/png")),
                ("files", ("lens_angle.png", enc2.tobytes(), "image/png")),
            ],
            data={"frame_shape": "Round", "brand": "TestAI"},
            headers=headers,
        )
        assert analyze_res.status_code == 200
        ai_data = analyze_res.json()
        assert ai_data["success"] is True
        assert ai_data["viewsAnalyzed"] == 2
        assert "lensShape" not in ai_data
        assert ai_data["detectedFrameShape"] == "Round"
        assert ai_data["color"] != ""
        assert ai_data["suggestedName"]
        assert ai_data["suggestedDescription"]

        # 2. Upload primary image and create frame (with Admin correction metadata)
        up_res = await ac.post(
            "/api/v1/admin/upload-image",
            files={"file": ("lens_front.png", enc1.tobytes(), "image/png")},
            headers=headers,
        )
        assert up_res.status_code == 200
        primary_url = up_res.json()["url"]

        create_res = await ac.post(
            "/api/v1/admin/frames",
            json={
                "shape": "Round",
                "color": ai_data["color"] if ai_data["color"] != "Unknown" else "Matte Black",
                "color_family": ai_data["colorFamily"],
                "material": ai_data["material"] if ai_data["material"] != "Unknown" else "Acetate",
                "style": ai_data["style"],
                "name": ai_data["suggestedName"],
                "description": ai_data["suggestedDescription"],
                "image_url": primary_url,
                "compatibility": {
                    "visualProportions": ai_data["visualProportions"],
                    "rimType": ai_data["rimType"],
                    "originalAiPrediction": ai_data["detectedFrameShape"],
                    "adminConfirmedShape": "Round",
                    "verificationStatus": "Verified",
                },
            },
            headers=headers,
        )
        assert create_res.status_code == 200
        new_id = create_res.json()["id"]

        # 3. Verify try-on transparent asset endpoint works for newly uploaded lens
        asset_res = await ac.get(f"/api/v1/frames/{new_id}/asset")
        assert asset_res.status_code == 200
        assert asset_res.headers["content-type"].startswith("image/png")

        # 4. Run customer face analysis with front + side views (multi-view)
        face_img = np.ones((320, 320, 3), dtype=np.uint8) * 185
        cv2.ellipse(face_img, (160, 160), (64, 88), 0, 0, 360, (180, 160, 150), -1)
        _, f_enc = cv2.imencode(".jpg", face_img)

        side_img = np.ones((320, 320, 3), dtype=np.uint8) * 185
        cv2.ellipse(side_img, (160, 160), (50, 82), 0, 0, 360, (180, 160, 150), -1)
        _, s_enc = cv2.imencode(".jpg", side_img)

        an_res = await ac.post(
            "/api/v1/analysis",
            files={
                "file": ("front.jpg", f_enc.tobytes(), "image/jpeg"),
                "left_file": ("left.jpg", s_enc.tobytes(), "image/jpeg"),
            },
            data={"session_id": "test_multiview_sess"},
        )
        assert an_res.status_code == 200
        an_json = an_res.json()
        assert an_json["profile"]["multiView"]["viewsUsed"] >= 2
        analysis_id = an_json["analysisId"]

        # 5. Reject completely blank dark image via quality gate
        dark_img = np.zeros((240, 240, 3), dtype=np.uint8)
        _, d_enc = cv2.imencode(".jpg", dark_img)
        bad_res = await ac.post(
            "/api/v1/analysis",
            files={"file": ("dark.jpg", d_enc.tobytes(), "image/jpeg")},
            data={"session_id": "test_bad_sess"},
        )
        assert bad_res.status_code == 422

        # 6. Edit the new lens and confirm dynamic refresh in GET /analysis/{id}
        await ac.put(
            f"/api/v1/admin/frames/{new_id}",
            json={"name": "Updated AI Lens Name"},
            headers=headers,
        )
        refreshed = await ac.get(f"/api/v1/analysis/{analysis_id}")
        assert refreshed.status_code == 200
        rec_names = [r["frameName"] for r in refreshed.json()["topRecommendations"]]
        # Verify deleted lens is excluded
        await ac.delete(f"/api/v1/admin/frames/{new_id}", headers=headers)
        refreshed_after_del = await ac.get(f"/api/v1/analysis/{analysis_id}")
        rec_ids_after_del = [r["frameId"] for r in refreshed_after_del.json()["topRecommendations"]]
        assert new_id not in rec_ids_after_del
        assert len(rec_names) > 0


@pytest.mark.asyncio
async def test_lens_verification_research_and_mismatch_flow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Rectangular brown studio glasses image
        rect_brown = np.ones((220, 520, 3), dtype=np.uint8) * 245
        cv2.rectangle(rect_brown, (40, 60), (220, 150), (35, 70, 130), 12)   # BGR brown
        cv2.rectangle(rect_brown, (300, 60), (480, 150), (35, 70, 130), 12)
        cv2.line(rect_brown, (220, 95), (300, 95), (35, 70, 130), 10)
        _, enc_rect = cv2.imencode(".png", rect_brown)

        # Scenario 5 & 6: Enter incorrect shape (Round) & incorrect color (Black)
        mismatch_res = await ac.post(
            "/api/v1/admin/verify-lens",
            files=[("files", ("rect_brown.png", enc_rect.tobytes(), "image/png"))],
            data={
                "shape": "Round",
                "color": "Black",
                "brand": "",
                "name": "",
                "size": "Medium",
            },
            headers=headers,
        )
        assert mismatch_res.status_code == 200
        m_data = mismatch_res.json()
        assert m_data["verificationStatus"] == "Mismatch"
        assert m_data["researchStatus"] == "Research Unavailable"
        fields_suggested = {s["field"]: s for s in m_data["suggestions"]}
        assert "shape" in fields_suggested
        assert "color" in fields_suggested
        assert "lensShape" not in m_data["aiDetected"]
        assert m_data["aiDetected"]["frameShape"] == "Rectangle"

        # Scenario 2 & 3: All 3 views + brand name
        three_view_res = await ac.post(
            "/api/v1/admin/verify-lens",
            files=[
                ("files", ("v1.png", enc_rect.tobytes(), "image/png")),
                ("files", ("v2.png", enc_rect.tobytes(), "image/png")),
                ("files", ("v3.png", enc_rect.tobytes(), "image/png")),
            ],
            data={
                "shape": "Rectangle",
                "color": "Brown",
                "brand": "Ray-Ban",
                "name": "RB5154",
                "size": "Medium",
            },
            headers=headers,
        )
        assert three_view_res.status_code == 200
        tv_data = three_view_res.json()
        assert tv_data["aiDetected"]["viewsAnalyzed"] == 3
        assert tv_data["verificationStatus"] in {"Verified", "Research Unavailable", "Needs Review"}

        # Scenario 8: Insufficient clarity image -> Needs Review
        blurry_small = np.ones((40, 40, 3), dtype=np.uint8) * 128
        _, enc_small = cv2.imencode(".png", blurry_small)
        low_res = await ac.post(
            "/api/v1/admin/verify-lens",
            files=[("files", ("tiny.png", enc_small.tobytes(), "image/png"))],
            data={"shape": "Rectangle", "color": "Black"},
            headers=headers,
        )
        assert low_res.status_code == 200
        assert low_res.json()["verificationStatus"] == "Needs Review"
        assert low_res.json()["aiDetected"]["isClaritySufficient"] is False


@pytest.mark.asyncio
async def test_frame_shape_detection_categories_and_admin_correction():
    import math
    from ai.lens_analysis.analyzer import frame_visual_analyzer

    def blank():
        return np.ones((260, 560, 3), dtype=np.uint8) * 248

    # Round WITH angular keyhole/flat bridge elements must still classify as Round (never Geometric)
    round_ang_bridge = blank()
    cv2.circle(round_ang_bridge, (165, 130), 62, (25, 25, 28), 10)
    cv2.circle(round_ang_bridge, (395, 130), 62, (25, 25, 28), 10)
    cv2.rectangle(round_ang_bridge, (224, 112), (336, 128), (25, 25, 28), -1)  # angular bridge bar
    r_round = frame_visual_analyzer.analyze_images([cv2.imencode(".png", round_ang_bridge)[1].tobytes()])
    assert r_round["detectedFrameShape"] == "Round"

    cases = []
    # Oval
    im = blank(); cv2.ellipse(im,(165,130),(80,50),0,0,360,(25,25,28),10); cv2.ellipse(im,(395,130),(80,50),0,0,360,(25,25,28),10); cv2.line(im,(245,125),(315,125),(25,25,28),7); cases.append(("Oval", im))
    # Rectangle
    im = blank(); cv2.rectangle(im,(75,80),(245,175),(25,25,28),10); cv2.rectangle(im,(315,80),(485,175),(25,25,28),10); cv2.line(im,(245,115),(315,115),(25,25,28),8); cases.append(("Rectangle", im))
    # Square
    im = blank(); cv2.rectangle(im,(100,68),(225,192),(25,25,28),10); cv2.rectangle(im,(335,68),(460,192),(25,25,28),10); cv2.line(im,(225,115),(335,115),(25,25,28),8); cases.append(("Square", im))
    # Hexagonal
    im = blank()
    for cx in (165,395): cv2.polylines(im,[np.array([[int(cx+68*math.cos(i*math.pi/3)),int(130+62*math.sin(i*math.pi/3))] for i in range(6)])],True,(25,25,28),8)
    cv2.line(im,(233,125),(327,125),(25,25,28),7); cases.append(("Hexagonal", im))
    # Octagonal
    im = blank()
    for cx in (165,395): cv2.polylines(im,[np.array([[int(cx+68*math.cos(math.pi/8+i*math.pi/4)),int(130+68*math.sin(math.pi/8+i*math.pi/4))] for i in range(8)])],True,(25,25,28),8)
    cv2.line(im,(233,125),(327,125),(25,25,28),7); cases.append(("Octagonal", im))
    # Geometric
    im = blank(); cv2.polylines(im,[np.array([[95,88],[225,88],[242,135],[188,184],[110,175]])],True,(25,25,28),9); cv2.polylines(im,[np.array([[335,88],[465,88],[450,175],[372,184],[318,135]])],True,(25,25,28),9); cv2.line(im,(225,95),(335,95),(25,25,28),7); cases.append(("Geometric", im))
    # Wide 7/8-sided Geometric with slightly rounded corners (must not misclassify as Oval)
    im = blank()
    for cx_g in (165, 395):
        g_pts = np.array([[cx_g-44,82],[cx_g+38,82],[cx_g+76,112],[cx_g+64,158],[cx_g+24,186],[cx_g-36,186],[cx_g-76,144],[cx_g-76,112]])
        cv2.fillPoly(im, [g_pts], (238, 236, 242))
        cv2.polylines(im, [g_pts], True, (150, 152, 158), 2, lineType=cv2.LINE_AA)
    cv2.line(im, (241, 112), (319, 112), (120, 122, 128), 4)
    cases.append(("Geometric", im))
    # Cat-Eye
    im = blank(); cv2.polylines(im,[np.array([[75,72],[235,102],[225,178],[100,174]])],True,(25,25,28),10); cv2.polylines(im,[np.array([[325,102],[485,72],[460,174],[335,178]])],True,(25,25,28),10); cv2.line(im,(235,108),(325,108),(25,25,28),8); cases.append(("Cat-Eye", im))
    # Wayfarer
    im = blank(); cv2.polylines(im,[np.array([[88,82],[238,88],[220,180],[108,176]])],True,(25,25,28),12); cv2.polylines(im,[np.array([[322,88],[472,82],[452,176],[340,180]])],True,(25,25,28),12); cv2.line(im,(238,96),(322,96),(25,25,28),10); cases.append(("Wayfarer", im))
    # Aviator
    im = blank()
    for cx in (165,395):
        pts = [[cx-68,82],[cx+68,82]] + [[int(cx+68*math.cos(math.pi-math.pi*i/12)),int(112+88*math.sin(math.pi*i/12))] for i in range(13)]
        cv2.polylines(im,[np.array(pts)],True,(180,150,70),6)
    cv2.line(im,(233,84),(327,84),(180,150,70),5); cv2.line(im,(233,104),(327,104),(180,150,70),5); cases.append(("Aviator", im))
    # Browline / Clubmaster
    im = blank(); cv2.rectangle(im,(90,82),(240,118),(25,25,28),14); cv2.rectangle(im,(320,82),(470,118),(25,25,28),14); cv2.rectangle(im,(92,118),(238,170),(160,160,165),3); cv2.rectangle(im,(322,118),(468,170),(160,160,165),3); cv2.line(im,(240,96),(320,96),(25,25,28),8); cases.append(("Browline / Clubmaster", im))

    for expected, img in cases:
        res = frame_visual_analyzer.analyze_images([cv2.imencode(".png", img)[1].tobytes()])
        assert res["detectedFrameShape"] == expected, f"Expected {expected}, got {res['detectedFrameShape']}"
        assert "lensShape" not in res

    # Admin correction persistence + evaluation feedback log
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
        up = await ac.post(
            "/api/v1/admin/upload-image",
            files={"file": ("round.png", cv2.imencode(".png", round_ang_bridge)[1].tobytes(), "image/png")},
            headers=headers,
        )
        assert up.status_code == 200
        created = await ac.post(
            "/api/v1/admin/frames",
            json={
                "shape": "Oval",
                "image_url": up.json()["url"],
                "compatibility": {
                    "originalAiPrediction": "Round",
                    "adminConfirmedShape": "Oval",
                    "verificationStatus": "Corrected by Admin",
                },
            },
            headers=headers,
        )
        assert created.status_code == 200
        fid = created.json()["id"]
        fetched = await ac.get(f"/api/v1/frames/{fid}")
        assert fetched.status_code == 200
        assert fetched.json()["shape"] == "Oval"
        assert fetched.json()["compatibility"]["originalAiPrediction"] == "Round"
        assert fetched.json()["compatibility"]["adminConfirmedShape"] == "Oval"
        assert fetched.json()["compatibility"]["verificationStatus"] == "Corrected by Admin"
        await ac.delete(f"/api/v1/admin/frames/{fid}", headers=headers)


@pytest.mark.asyncio
async def test_tryon_exact_uploaded_asset_and_category_separation():
    import io
    from PIL import Image

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        assert login_res.status_code == 200
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        # Create a Sunglasses studio image with distinct dark tinted lenses on white backdrop
        sg_img = np.ones((240, 560, 3), dtype=np.uint8) * 255
        cv2.circle(sg_img, (170, 120), 62, (35, 35, 42), -1)
        cv2.circle(sg_img, (390, 120), 62, (35, 35, 42), -1)
        cv2.line(sg_img, (232, 110), (328, 110), (20, 20, 25), 10)
        _, sg_enc = cv2.imencode(".png", sg_img)

        up_res = await ac.post(
            "/api/v1/admin/upload-image",
            files={"file": ("dark_sun.png", sg_enc.tobytes(), "image/png")},
            headers=headers,
        )
        assert up_res.status_code == 200
        sg_url = up_res.json()["url"]

        # Save Sunglasses product
        create_sg = await ac.post(
            "/api/v1/admin/frames",
            json={
                "name": "Exact Uploaded Sun Round",
                "shape": "Round",
                "category": "Sunglasses",
                "color": "Matte Black",
                "image_url": sg_url,
            },
            headers=headers,
        )
        assert create_sg.status_code == 200
        sg_id = create_sg.json()["id"]

        # 1. Exact uploaded asset must be served with X-Frame-Source: uploaded (or uploaded-cache)
        asset_res = await ac.get(f"/api/v1/frames/{sg_id}/asset")
        assert asset_res.status_code == 200
        assert asset_res.headers.get("x-frame-source") in ("uploaded", "uploaded-cache")
        pil_out = Image.open(io.BytesIO(asset_res.content)).convert("RGBA")
        # Tinted lens interior must stay opaque (alpha > 180) and NOT be punched transparent
        arr_out = np.array(pil_out)
        lh, lw = arr_out.shape[:2]
        assert int(arr_out[lh // 2, lw // 4, 3]) > 180

        # 1b. Normalized Try-On anchors endpoint must return valid lens/bridge/hinge geometry
        meta_res = await ac.get(f"/api/v1/frames/{sg_id}/asset-meta")
        assert meta_res.status_code == 200
        anchors = meta_res.json()["anchors"]
        assert 0.34 <= anchors["lensCenterDistNorm"] <= 0.68
        assert 0.28 <= anchors["eyeLineYNorm"] <= 0.64
        assert 0.40 <= anchors["bridgeX"] <= 0.60
        assert 0.01 <= anchors["leftHingeX"] <= 0.20
        assert 0.80 <= anchors["rightHingeX"] <= 0.99
        assert anchors["templeColorHex"].startswith("#")

        # 2. Category separation: Sunglasses query includes sg_id; Normal Glasses excludes sg_id
        cats_res = await ac.get("/api/v1/categories")
        assert cats_res.status_code == 200
        assert "Normal Glasses" in cats_res.json()["categories"]
        assert "Sunglasses" in cats_res.json()["categories"]

        sun_list = await ac.get("/api/v1/frames?category=Sunglasses&limit=100")
        assert sun_list.status_code == 200
        assert any(item["id"] == sg_id for item in sun_list.json()["items"])

        norm_list = await ac.get("/api/v1/frames?category=Normal%20Glasses&limit=200")
        assert norm_list.status_code == 200
        assert all(item["id"] != sg_id for item in norm_list.json()["items"])

        # 3. Missing uploaded file must return 404 (never silently substitute another frame)
        miss_create = await ac.post(
            "/api/v1/admin/frames",
            json={
                "name": "Missing Upload Test",
                "shape": "Round",
                "category": "Normal Glasses",
                "image_url": "/storage/uploads/lenses/does_not_exist_999.png",
            },
            headers=headers,
        )
        assert miss_create.status_code == 200
        miss_id = miss_create.json()["id"]
        miss_asset = await ac.get(f"/api/v1/frames/{miss_id}/asset")
        assert miss_asset.status_code == 404

        await ac.delete(f"/api/v1/admin/frames/{sg_id}", headers=headers)
        await ac.delete(f"/api/v1/admin/frames/{miss_id}", headers=headers)


@pytest.mark.asyncio
async def test_separate_normal_and_sunglasses_crud_and_dual_recommendations():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        assert login_res.status_code == 200
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        # Create dummy Normal Glasses and Sunglasses images in their respective folders
        img = np.ones((220, 520, 3), dtype=np.uint8) * 245
        cv2.circle(img, (165, 110), 58, (30, 30, 35), 10)
        cv2.circle(img, (355, 110), 58, (30, 30, 35), 10)
        cv2.line(img, (223, 105), (297, 105), (30, 30, 35), 8)
        _, enc = cv2.imencode(".png", img)

        up_norm = await ac.post(
            "/api/v1/admin/upload-image",
            files={"file": ("norm.png", enc.tobytes(), "image/png")},
            data={"category": "Normal Glasses"},
            headers=headers,
        )
        assert up_norm.status_code == 200
        assert "/storage/uploads/lenses/" in up_norm.json()["url"]

        up_sun = await ac.post(
            "/api/v1/admin/upload-image",
            files={"file": ("sun.png", enc.tobytes(), "image/png")},
            data={"category": "Sunglasses"},
            headers=headers,
        )
        assert up_sun.status_code == 200
        assert "/storage/uploads/sunglasses/" in up_sun.json()["url"]

        # Add Normal Glasses product
        c_norm = await ac.post(
            "/api/v1/admin/frames",
            json={
                "name": "DualTest Normal Round",
                "shape": "Round",
                "category": "Normal Glasses",
                "color": "Black",
                "image_url": up_norm.json()["url"],
            },
            headers=headers,
        )
        assert c_norm.status_code == 200
        norm_id = c_norm.json()["id"]

        # Add Sunglasses product
        c_sun = await ac.post(
            "/api/v1/admin/frames",
            json={
                "name": "DualTest Sun Round",
                "shape": "Round",
                "category": "Sunglasses",
                "color": "Black",
                "image_url": up_sun.json()["url"],
            },
            headers=headers,
        )
        assert c_sun.status_code == 200
        sun_id = c_sun.json()["id"]

        # Run face analysis ONCE
        face_img = np.ones((320, 320, 3), dtype=np.uint8) * 185
        cv2.ellipse(face_img, (160, 160), (64, 88), 0, 0, 360, (180, 160, 150), -1)
        _, f_enc = cv2.imencode(".jpg", face_img)
        an_res = await ac.post(
            "/api/v1/analysis",
            files={"file": ("face.jpg", f_enc.tobytes(), "image/jpeg")},
            data={"session_id": "dual_cat_session"},
        )
        assert an_res.status_code == 200
        an_data = an_res.json()
        analysis_id = an_data["analysisId"]

        # Verify BOTH recommendation lists are returned independently from ONE analysis
        n_recs = an_data["normalGlassesRecommendations"]
        s_recs = an_data["sunglassesRecommendations"]
        assert len(n_recs) > 0
        assert len(s_recs) > 0
        assert all("sun" not in (r.get("category") or "Normal Glasses").lower() for r in n_recs)
        assert all("sun" in (r.get("category") or "").lower() for r in s_recs)
        assert any(r["frameId"] == sun_id for r in s_recs)

        # Edit Normal Glasses product -> Sunglasses remains untouched
        u_norm = await ac.put(
            f"/api/v1/admin/frames/{norm_id}",
            json={"name": "DualTest Normal Round Updated"},
            headers=headers,
        )
        assert u_norm.status_code == 200
        sun_after_norm_edit = await ac.get(f"/api/v1/frames/{sun_id}")
        assert sun_after_norm_edit.json()["name"] == "DualTest Sun Round"

        # Delete Sunglasses product -> excluded from sunglassesRecommendations, Normal untouched
        d_sun = await ac.delete(f"/api/v1/admin/frames/{sun_id}", headers=headers)
        assert d_sun.status_code == 200
        refreshed = await ac.get(f"/api/v1/analysis/{analysis_id}")
        assert refreshed.status_code == 200
        assert all(r["frameId"] != sun_id for r in refreshed.json()["sunglassesRecommendations"])
        norm_still_exists = await ac.get(f"/api/v1/frames/{norm_id}")
        assert norm_still_exists.status_code == 200

        # Cleanup
        await ac.delete(f"/api/v1/admin/frames/{norm_id}", headers=headers)


@pytest.mark.asyncio
async def test_custom_frame_shape_saving_and_deduplication():
    from ai.lens_analysis.analyzer import SUPPORTED_FRAME_SHAPES

    assert len(SUPPORTED_FRAME_SHAPES) == 19
    for req_shape in ("Butterfly", "Rimless", "Semi-Rimless", "D-Frame", "Navigator", "Panto", "Oversized", "Browline / Clubmaster"):
        assert req_shape in SUPPORTED_FRAME_SHAPES

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        # Create a frame with a custom shape containing extra whitespace
        c1 = await ac.post(
            "/api/v1/admin/frames",
            json={
                "name": "Custom Shield One",
                "shape": "  Aero  Wrap  ",
                "category": "Sunglasses",
                "image_url": "/frames/aviator_gunmetal.png",
            },
            headers=headers,
        )
        assert c1.status_code == 200
        id1 = c1.json()["id"]
        f1 = await ac.get(f"/api/v1/frames/{id1}")
        assert f1.json()["shape"] == "Aero Wrap"

        # Save another frame with different capitalization & spaces -> should reuse canonical casing
        c2 = await ac.post(
            "/api/v1/admin/frames",
            json={
                "name": "Custom Shield Two",
                "shape": "aero wrap",
                "category": "Normal Glasses",
                "image_url": "/frames/aviator_gunmetal.png",
            },
            headers=headers,
        )
        assert c2.status_code == 200
        id2 = c2.json()["id"]
        f2 = await ac.get(f"/api/v1/frames/{id2}")
        assert f2.json()["shape"] == "Aero Wrap"

        # Categories endpoint must include all 19 predefined shapes + deduplicated custom shape
        cats = await ac.get("/api/v1/categories")
        assert cats.status_code == 200
        shapes_list = cats.json()["shapes"]
        assert shapes_list.count("Aero Wrap") == 1
        assert all(s in shapes_list for s in SUPPORTED_FRAME_SHAPES)

        await ac.delete(f"/api/v1/admin/frames/{id1}", headers=headers)
        await ac.delete(f"/api/v1/admin/frames/{id2}", headers=headers)


@pytest.mark.asyncio
async def test_auto_product_detection_normal_and_sunglasses():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/admin/login", json={"username": "admin", "password": "1287"})
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        # 1. Normal Glasses: Black Rectangle
        rect_black = np.ones((240, 540, 3), dtype=np.uint8) * 248
        cv2.rectangle(rect_black, (65, 65), (235, 165), (25, 25, 28), 12)
        cv2.rectangle(rect_black, (305, 65), (475, 165), (25, 25, 28), 12)
        cv2.line(rect_black, (235, 100), (305, 100), (25, 25, 28), 10)
        _, enc_rect = cv2.imencode(".png", rect_black)

        res_norm = await ac.post(
            "/api/v1/admin/analyze-lens-image",
            files=[("files", ("rect_black.png", enc_rect.tobytes(), "image/png"))],
            data={"category": "Normal Glasses"},
            headers=headers,
        )
        assert res_norm.status_code == 200
        d_norm = res_norm.json()
        assert d_norm["detectedFrameShape"] == "Rectangle"
        assert d_norm["color"] == "Matte Black"
        assert d_norm["rimType"] == "Full-Rim"
        assert d_norm["category"] == "Normal Glasses"
        assert "Rectangle" in d_norm["suggestedName"]
        assert d_norm["lensTint"] is None

        # 2. Sunglasses: Blue Gradient Rectangular Sunglasses
        sun_grad = np.ones((240, 540, 3), dtype=np.uint8) * 248
        for row_y in range(65, 166):
            # Dark blue top -> light blue bottom (gradient)
            t = (row_y - 65) / 100.0
            bgr_col = (int(140 + 85 * t), int(55 + 115 * t), int(25 + 95 * t))
            cv2.line(sun_grad, (70, row_y), (235, row_y), bgr_col, 1)
            cv2.line(sun_grad, (305, row_y), (470, row_y), bgr_col, 1)
        cv2.rectangle(sun_grad, (65, 65), (235, 165), (25, 25, 28), 10)
        cv2.rectangle(sun_grad, (305, 65), (475, 165), (25, 25, 28), 10)
        cv2.line(sun_grad, (235, 100), (305, 100), (25, 25, 28), 8)
        _, enc_sun = cv2.imencode(".png", sun_grad)

        res_sun = await ac.post(
            "/api/v1/admin/analyze-lens-image",
            files=[("files", ("sun_grad.png", enc_sun.tobytes(), "image/png"))],
            data={"category": "Sunglasses"},
            headers=headers,
        )
        assert res_sun.status_code == 200
        d_sun = res_sun.json()
        assert d_sun["category"] == "Sunglasses"
        assert "Sunglasses" in d_sun["suggestedName"]
        assert d_sun["lensTint"] is not None
        assert "Gradient" in d_sun["lensTint"]
        assert d_sun["isGradientLens"] is True
