from app.auth import _configured_keys
from app.schemas import AppointmentIn


def test_appointment_payload_accepts_hospital_aliases():
    payload = AppointmentIn.model_validate(
        {
            "booking_id": "B-42",
            "patient": {
                "hn": "HN-1",
                "patient_name": "Maya Chen",
                "dob": "1992-04-20",
                "mobile": "+66810001111",
            },
            "appointment_time": "2026-06-01T09:00:00+07:00",
            "end_time": "2026-06-01T09:30:00+07:00",
            "department": "cardiology",
        }
    )

    assert payload.external_appointment_id == "B-42"
    assert payload.patient.external_patient_id == "HN-1"
    assert payload.patient.full_name == "Maya Chen"


def test_hospital_api_keys_are_parsed_from_settings():
    keys = _configured_keys()

    assert keys["BKK-GENERAL"] == "change-me-bkk"
