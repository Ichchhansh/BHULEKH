import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from main import app, parse_cors_origins
import seed_data

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    seed_data.seed_database()

def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "OPERATIONAL"

def test_parcels_list_and_filter():
    res = client.get("/api/parcels")
    assert res.status_code == 200
    parcels = res.json()
    assert len(parcels) >= 7
    
    # Filter by state
    res_up = client.get("/api/parcels?state=Uttar Pradesh")
    assert res_up.status_code == 200
    assert len(res_up.json()) >= 5

def test_parcel_detail_and_authorities():
    # Check UP parcel
    res_up = client.get("/api/parcels/UP-GZB-IND-00012345")
    assert res_up.status_code == 200
    data_up = res_up.json()
    assert "Uttar Pradesh" in data_up["revenue_authority"]
    assert data_up["area_sqft"] == 4850.0

    # Check Karnataka parcel
    res_ka = client.get("/api/parcels/KA-BNG-IND-00067123")
    assert res_ka.status_code == 200
    data_ka = res_ka.json()
    assert "Government of Karnataka" in data_ka["revenue_authority"]

def test_public_search_privacy():
    res = client.get("/api/parcels?search=Govindpuri")
    assert res.status_code == 200
    parcels = res.json()
    assert len(parcels) > 0
    first = parcels[0]
    assert "aadhaar" not in first
    assert "pan" not in first

def test_blockchain_ledger_verification_and_tamper_detection():
    # 1. Verify clean chain
    res = client.get("/api/ledger/verify-chain")
    assert res.status_code == 200
    assert res.json()["is_valid"] is True

    # 2. Simulate tampering with Block #1
    tamper_res = client.post("/api/ledger/simulate-tamper", json={
        "block_index": 1,
        "tampered_payload_field": "status",
        "fraudulent_value": "FRAUDULENT_TAMPERED_ENTRY"
    })
    assert tamper_res.status_code == 200
    tamper_data = tamper_res.json()
    assert tamper_data["verification_result"]["is_valid"] is False
    assert tamper_data["verification_result"]["corrupted_at_index"] == 1

    # 3. Reset ledger
    reset_res = client.post("/api/ledger/reset-tamper")
    assert reset_res.status_code == 200
    
    # Verify chain is clean again
    verify_again = client.get("/api/ledger/verify-chain")
    assert verify_again.json()["is_valid"] is True

def test_application_workflow_approval_to_block_minting():
    # Submit application
    create_payload = {
        "parcel_id": "UP-GZB-IND-00012345",
        "buyer_name": "Siddharth Malhotra",
        "buyer_masked_aadhaar": "XXXX-XXXX-3312",
        "buyer_phone_masked": "+91 99XXX-XX111",
        "transfer_type": "SALE_DEED_MUTATION",
        "declared_value_lakhs": 85.0,
        "stamp_duty_paid_lakhs": 5.95,
        "documents": [
            {
                "doc_type": "SALE_DEED",
                "title": "Registered Sale Deed",
                "file_name": "Deed_Siddharth_2026.pdf"
            }
        ]
    }
    create_res = client.post("/api/applications?applicant_id=usr_citizen_1", json=create_payload)
    assert create_res.status_code == 200
    app_data = create_res.json()
    app_id = app_data["id"]

    # Step 0: Revenue Officer Approves
    r0 = client.post(f"/api/applications/{app_id}/officer-action", json={
        "action": "APPROVE",
        "officer_id": "usr_revenue_1",
        "officer_name": "Vikramaditya Singh",
        "role": "REVENUE_OFFICER",
        "remarks": "Revenue records verified and verified clear."
    })
    assert r0.status_code == 200

    # Step 1: Survey Officer Approves
    r1 = client.post(f"/api/applications/{app_id}/officer-action", json={
        "action": "APPROVE",
        "officer_id": "usr_survey_1",
        "officer_name": "Ananya Deshmukh",
        "role": "SURVEY_OFFICER",
        "remarks": "Cadastral boundaries verified on GIS map."
    })
    assert r1.status_code == 200

    # Step 2: Legal Officer Approves
    r2 = client.post(f"/api/applications/{app_id}/officer-action", json={
        "action": "APPROVE",
        "officer_id": "usr_legal_1",
        "officer_name": "Suresh Nambiar",
        "role": "LEGAL_OFFICER",
        "remarks": "No pending court disputes or bank charges found."
    })
    assert r2.status_code == 200

    # Step 3: Registration Officer Approves
    r3 = client.post(f"/api/applications/{app_id}/officer-action", json={
        "action": "APPROVE",
        "officer_id": "usr_reg_1",
        "officer_name": "Meenakshi Sundaram",
        "role": "REGISTRATION_OFFICER",
        "remarks": "Registered sale deed and stamp duty verified."
    })
    assert r3.status_code == 200

    # Step 4: SDM Final Approves -> Should Mint Block & Update Parcel Owner!
    r4 = client.post(f"/api/applications/{app_id}/officer-action", json={
        "action": "APPROVE",
        "officer_id": "usr_sdm_1",
        "officer_name": "Dr. Arvind Saxena, IAS",
        "role": "SDM_APPROVER",
        "remarks": "Statutory mutation approved. Executive order issued."
    })
    assert r4.status_code == 200
    final_data = r4.json()
    assert final_data["status"] == "APPROVED"
    assert final_data["final_ledger_block_index"] is not None

    # Verify parcel owner updated
    p_res = client.get("/api/parcels/UP-GZB-IND-00012345")
    assert p_res.status_code == 200
    assert p_res.json()["current_owner_name"] == "Siddharth Malhotra"


def test_parcel_listing_pagination_is_stable():
    first = client.get("/api/parcels?offset=0&limit=2")
    second = client.get("/api/parcels?offset=2&limit=2")
    assert first.status_code == 200
    assert second.status_code == 200
    first_ids = [parcel["id"] for parcel in first.json()]
    second_ids = [parcel["id"] for parcel in second.json()]
    assert len(first_ids) == 2
    assert len(second_ids) == 2
    assert set(first_ids).isdisjoint(second_ids)


def test_parcel_listing_rejects_invalid_pagination():
    assert client.get("/api/parcels?limit=0").status_code == 422
    assert client.get("/api/parcels?limit=501").status_code == 422
    assert client.get("/api/parcels?offset=-1").status_code == 422


def test_cors_allows_local_frontend_and_rejects_unknown_origin():
    allowed = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"

    rejected = client.options(
        "/api/health",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers


def test_application_submission_rejects_invalid_amounts_and_buyer_name():
    base = {
        "parcel_id": "UP-GZB-IND-00012345",
        "buyer_name": "Valid Buyer",
        "declared_value_lakhs": 85.0,
        "stamp_duty_paid_lakhs": 5.95,
    }
    zero_value = {**base, "declared_value_lakhs": 0}
    negative_duty = {**base, "stamp_duty_paid_lakhs": -1}
    empty_buyer = {**base, "buyer_name": " "}
    for payload in (zero_value, negative_duty, empty_buyer):
        response = client.post("/api/applications", json=payload)
        assert response.status_code == 422


def test_application_submission_returns_not_found_for_unknown_parcel():
    response = client.post("/api/applications", json={
        "parcel_id": "parcel-does-not-exist",
        "buyer_name": "Valid Buyer",
        "declared_value_lakhs": 10,
        "stamp_duty_paid_lakhs": 0,
    })
    assert response.status_code == 404


def test_application_listing_supports_pagination():
    payload = {
        "parcel_id": "UP-GZB-IND-00012345",
        "buyer_name": "Pagination Buyer",
        "declared_value_lakhs": 20,
        "stamp_duty_paid_lakhs": 1,
        "documents": [{"file_name": "registered-deed.pdf"}],
    }
    first_create = client.post("/api/applications", json=payload)
    second_create = client.post("/api/applications", json={**payload, "buyer_name": "Second Pagination Buyer"})
    assert first_create.status_code == 200
    assert second_create.status_code == 200

    first_page = client.get("/api/applications?offset=0&limit=1")
    second_page = client.get("/api/applications?offset=1&limit=1")
    assert first_page.status_code == 200
    assert second_page.status_code == 200
    assert len(first_page.json()) == 1
    assert len(second_page.json()) == 1
    assert first_page.json()[0]["id"] != second_page.json()[0]["id"]
    assert first_create.json()["documents"][0]["id"] != second_create.json()["documents"][0]["id"]
    assert client.get("/api/applications?limit=501").status_code == 422


def test_property_listing_rejects_non_positive_prices():
    response = client.post(
        "/api/parcels/UP-GZB-IND-00012345/toggle-listing",
        json={"is_for_sale": True, "listing_price_lakhs": -5},
    )
    assert response.status_code == 422


def test_audit_event_limit_must_be_positive():
    assert client.get("/api/audit-events?limit=0").status_code == 422
    assert client.get("/api/audit-events?limit=201").status_code == 422


def test_application_role_filter_matches_only_current_stage():
    response = client.post("/api/applications", json={
        "parcel_id": "UP-GZB-IND-00012345",
        "buyer_name": "Role Filter Buyer",
        "declared_value_lakhs": 15,
        "stamp_duty_paid_lakhs": 0,
    })
    assert response.status_code == 200
    application_id = response.json()["id"]

    revenue = client.get("/api/applications?role=REVENUE_OFFICER")
    survey = client.get("/api/applications?role=SURVEY_OFFICER")
    assert application_id in [item["id"] for item in revenue.json()]
    assert application_id not in [item["id"] for item in survey.json()]


def test_officer_action_rejects_unsupported_action_names():
    response = client.post("/api/applications/APP-2026-GZB-0101/officer-action", json={
        "action": "DELETE_APPLICATION",
        "officer_id": "officer-1",
        "officer_name": "Demo Officer",
        "role": "REVENUE_OFFICER",
    })
    assert response.status_code == 422


def test_citizen_correction_and_appeal_require_meaningful_remarks():
    correction = client.post(
        "/api/applications/APP-2026-GZB-0101/citizen-correction",
        json={"remarks": "no"},
    )
    appeal = client.post(
        "/api/applications/APP-2026-GZB-0101/citizen-appeal",
        json={"appeal_remarks": "short"},
    )
    assert correction.status_code == 422
    assert appeal.status_code == 422


def test_application_submission_rejects_whitespace_only_buyer_name():
    response = client.post("/api/applications", json={
        "parcel_id": "UP-GZB-IND-00012345",
        "buyer_name": "   ",
        "declared_value_lakhs": 10,
        "stamp_duty_paid_lakhs": 0,
    })
    assert response.status_code == 422


def test_cors_origin_parser_requires_explicit_origins():
    assert parse_cors_origins(" https://app.example, ,https://admin.example ") == [
        "https://app.example", "https://admin.example"
    ]
    with pytest.raises(ValueError, match="wildcard"):
        parse_cors_origins("*")


def test_parcel_search_rejects_oversized_filter_values():
    response = client.get("/api/parcels", params={"search": "x" * 101})
    assert response.status_code == 422


def test_parcel_boolean_filters_preserve_false_values():
    listed = client.get("/api/parcels?is_for_sale=true")
    unlisted = client.get("/api/parcels?is_for_sale=false")
    assert listed.status_code == 200
    assert unlisted.status_code == 200
    assert listed.json()
    assert unlisted.json()
    assert all(parcel["is_for_sale"] is True for parcel in listed.json())
    assert all(parcel["is_for_sale"] is False for parcel in unlisted.json())


def test_officer_rejection_requires_a_category():
    response = client.post("/api/applications/APP-2026-GZB-0101/officer-action", json={
        "action": "REJECT",
        "officer_id": "officer-1",
        "officer_name": "Demo Officer",
        "role": "REVENUE_OFFICER",
    })
    assert response.status_code == 422


def test_officer_delay_explanation_requires_text():
    response = client.post("/api/applications/APP-2026-GZB-0101/officer-action", json={
        "action": "SUBMIT_DELAY_EXPLANATION",
        "officer_id": "officer-1",
        "officer_name": "Demo Officer",
        "role": "REVENUE_OFFICER",
        "delay_explanation": "   ",
    })
    assert response.status_code == 422


def test_user_role_filter_returns_only_matching_users():
    response = client.get("/api/users?role=CITIZEN")
    assert response.status_code == 200
    assert response.json()
    assert all(user["role"] == "CITIZEN" for user in response.json())


def test_audit_event_filter_and_limit_are_applied():
    limited = client.get("/api/audit-events?limit=1")
    assert limited.status_code == 200
    assert len(limited.json()) <= 1
    events = client.get("/api/audit-events?entity_id=UP-GZB-IND-00012345")
    assert events.status_code == 200
    assert all(event["entity_id"] == "UP-GZB-IND-00012345" for event in events.json())


def test_application_submission_rejects_non_finite_amounts():
    for value in ("NaN", "Infinity", "-Infinity"):
        response = client.post("/api/applications", json={
            "parcel_id": "UP-GZB-IND-00012345",
            "buyer_name": "Finite Amount Buyer",
            "declared_value_lakhs": value,
            "stamp_duty_paid_lakhs": 0,
        })
        assert response.status_code == 422


def test_health_response_includes_timezone_aware_timestamp():
    response = client.get("/api/health")
    assert response.status_code == 200
    timestamp = datetime.fromisoformat(response.json()["timestamp"])
    assert timestamp.tzinfo is not None


def test_unknown_parcel_detail_returns_not_found():
    response = client.get("/api/parcels/parcel-that-does-not-exist")
    assert response.status_code == 404
