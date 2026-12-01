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
        assert data["total"] >= 32

        # Check filter
        res_filtered = await ac.get("/api/v1/frames?shape=Wayfarer")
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
        # Toggle favorite
        fav_res = await ac.post("/api/v1/favorites", json={"frameId": "FRAME_001", "sessionId": sess})
        assert fav_res.status_code == 200
        assert fav_res.json()["frameId"] == "FRAME_001"
        assert fav_res.json()["isFavorite"] is True

        # List favorites
        list_res = await ac.get(f"/api/v1/favorites?session_id={sess}")
        assert list_res.status_code == 200
        favs = list_res.json()
        assert len(favs) >= 1

        # Compare frames
        comp_res = await ac.post("/api/v1/compare", json={"frameIds": ["FRAME_001", "FRAME_002"], "sessionId": sess})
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

        # 3. Create lens with compulsory fields only (brand and price empty/omitted)
        create_res = await ac.post(
            "/api/v1/admin/frames",
            json={
                "lens_shape": "Round",
                "shape": "Oval",
                "image_url": primary_url,
            },
            headers=headers,
        )
        assert create_res.status_code == 200
        lens_id = create_res.json()["id"]

        # 4. Verify it appears in public /frames endpoint
        get_res = await ac.get(f"/api/v1/frames/{lens_id}")
        assert get_res.status_code == 200
        lens_data = get_res.json()
        assert lens_data["lens_shape"] == "Round"
        assert lens_data["shape"] == "Oval"
        assert lens_data["image_url"] == primary_url
        assert lens_data["price"] is None

        # 5. Edit lens
        upd_res = await ac.put(
            f"/api/v1/admin/frames/{lens_id}",
            json={"brand": "TestOptical", "price": 149.5, "lens_shape": "Square"},
            headers=headers,
        )
        assert upd_res.status_code == 200
        get_upd = await ac.get(f"/api/v1/frames/{lens_id}")
        assert get_upd.json()["brand"] == "TestOptical"
        assert get_upd.json()["price"] == 149.5
        assert get_upd.json()["lens_shape"] == "Square"

        # 6. Delete lens
        del_res = await ac.delete(f"/api/v1/admin/frames/{lens_id}", headers=headers)
        assert del_res.status_code == 200
        get_deleted = await ac.get(f"/api/v1/frames/{lens_id}")
        assert get_deleted.status_code == 404
