"""Tests for v1 authentication, profile, password update, and logout endpoints."""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_v1_auth_workflow():
    # 1. Register
    unique_user = "yash_test_v1"
    unique_email = "yash_test_v1@example.com"
    reg_res = client.post("/api/v1/auth/register", json={
        "username": unique_user,
        "email": unique_email,
        "password": "AUHPM2567@r"
    })
    assert reg_res.status_code == 200, reg_res.text
    reg_data = reg_res.json()
    token = reg_data["access_token"]
    assert token
    assert reg_data["user"]["username"] == unique_user

    headers = {"Authorization": f"Bearer {token}"}

    # 2. Login
    login_res = client.post("/api/v1/auth/login", json={
        "username": unique_email,
        "password": "AUHPM2567@r"
    })
    assert login_res.status_code == 200
    token2 = login_res.json()["access_token"]
    assert token2

    # 3. Get User (me)
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == unique_email

    # 4. Patch Profile
    patch_res = client.patch("/api/v1/user/profile", json={
        "fullName": "Yash Patel",
        "bio": "Full Stack Developer",
        "role": "Software Developer"
    }, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Yash Patel"
    assert patch_res.json()["bio"] == "Full Stack Developer"

    # 5. Update Password
    pw_res = client.post("/api/v1/auth/update-password", json={
        "old_password": "AUHPM2567@r",
        "new_password": "NewSecurePassword123@"
    }, headers=headers)
    assert pw_res.status_code == 200
    assert pw_res.json()["status"] == "success"

    # Verify old password fails
    fail_login = client.post("/api/v1/auth/login", json={
        "username": unique_email,
        "password": "AUHPM2567@r"
    })
    assert fail_login.status_code == 401

    # Verify new password succeeds
    good_login = client.post("/api/v1/auth/login", json={
        "username": unique_email,
        "password": "NewSecurePassword123@"
    })
    assert good_login.status_code == 200

    # 6. Logout
    logout_res = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_res.status_code == 200
    assert logout_res.json()["status"] == "success"
