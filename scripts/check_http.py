"""Verify already-running local API, dashboard proxy and MLflow over real HTTP."""
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
features = {"application_mode": 17, "course": 171, "previous_qualification": 1,
            "application_order": 5, "previous_qualification_grade": 122.0,
            "admission_grade": 127.3, "age_at_enrollment": 20,
            "daytime_evening_attendance": 1, "displaced": 1, "international": 0}
checks = []


def check(url, payload=None, expected=200):
    request = urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None,
                                    headers={"Content-Type": "application/json"})
    try:
        response = urllib.request.urlopen(request, timeout=120)
    except urllib.error.HTTPError as exc:
        response = exc
    status = response.code
    content = response.read()
    assert status == expected, (url, status, content[:200])
    checks.append({"url": url, "method": "POST" if payload is not None else "GET", "status": status})
    return content


def main():
    for path in ["health", "api/v1/health", "docs", "openapi.json", "api/summary", "api/model-performance",
                 "api/risk-distribution", "api/at-risk-students?limit=3", "api/shap-factors",
                 "api/fairness-audit", "api/fairness-mitigation", "api/oulad-summary", "api/v1/evaluation"]:
        check("http://127.0.0.1:8000/" + path)
    prediction = json.loads(check("http://127.0.0.1:8000/api/v1/predict", {"features": features, "explain": True}))
    assert 0 <= prediction["dropout_probability"] <= 1 and len(prediction["explanations"]) == 3
    check("http://127.0.0.1:8000/api/v1/predict", {"features": {**features, "target": "Dropout"}}, 422)
    assert b'<div id="root">' in check("http://127.0.0.1:5173/")
    check("http://127.0.0.1:5173/api/v1/health")
    check("http://127.0.0.1:5173/api/v1/predict", {"features": features})
    check("http://127.0.0.1:5000/health")
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "checks": checks,
              "prediction_probability": prediction["dropout_probability"], "model_id": prediction["model_id"]}
    (ROOT / "reports/http_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"PASS: {len(checks)} actual HTTP checks; prediction probability {prediction['dropout_probability']:.6f}")


if __name__ == "__main__":
    main()
