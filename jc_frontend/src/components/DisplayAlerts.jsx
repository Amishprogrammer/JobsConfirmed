import React, { useEffect, useState } from "react";
import { Button } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";
import { formatKeyword } from "../utils/KeywordFormatter";

export default function DisplayAlerts({
  token,
  keywordId,
  keyword,
  onBackClick,
  BACKEND_API_URL,
}) {
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    const fetchAlerts = async () => {
      try {
        const res = await fetch(`${BACKEND_API_URL}/api/alerts/${keywordId}`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });
        if (res.ok) {
          const data = await res.json();
          setAlerts(data);
        } else {
          console.error("Failed to fetch alerts");
        }
      } catch (err) {
        console.error(err);
      }
    };

    if (keywordId) fetchAlerts();
  }, [keywordId, keyword, token, BACKEND_API_URL]);

  return (
    <div>
      {/* Back button */}
      <Button
        variant="dark"
        className="mb-3 d-flex align-items-center"
        onClick={onBackClick}
      >
        <FaArrowLeft className="me-2" /> Back
      </Button>

      <h4>
        Alerts for{" "}
        {formatKeyword(keyword)}
      </h4>
      {alerts.length > 0 ? (
        alerts.map((alert) => (
          <div key={alert._id} className="p-3 mb-2 border rounded">
            <p>
              <strong>Experience:</strong> {alert.experience}
            </p>
            <p>
              <strong>Latest:</strong> {alert.latest ? "Yes" : "No"}
            </p>
            <p>
              <strong>Ease:</strong> {alert.ease ? "Yes" : "No"}
            </p>
            <p>
              <strong>Created:</strong>{" "}
              {new Date(alert.createdAt).toLocaleString()}
            </p>
            <p>
              <strong>Updated:</strong>{" "}
              {new Date(alert.updatedAt).toLocaleString()}
            </p>
          </div>
        ))
      ) : (
        <p>No alerts found for this keyword.</p>
      )}
    </div>
  );
}
