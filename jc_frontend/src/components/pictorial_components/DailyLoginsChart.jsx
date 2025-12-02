import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LabelList,
} from "recharts";
import { Dropdown } from "react-bootstrap";
import { apiFetch } from "../../utils/APIFetcher";

export default function DailyLoginBarChart({
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
}) {
  const [selectedDuration, setSelectedDuration] = useState(30);
  const [loginData, setLoginData] = useState([]);

  useEffect(() => {
    const fetchLoginMetrics = async () => {
      try {
        const res = await apiFetch(
          `${BACKEND_API_URL}/api/metrics/${college_id}/students/daily-logins?duration=${selectedDuration}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        const data = await res.json();
        setLoginData(data);
      } catch (err) {
        console.error("Error fetching daily login metrics:", err);
      }
    };

    fetchLoginMetrics();
  }, [BACKEND_API_URL, token, email, role, selectedDuration]);

  const handleDurationSelectForLoginHistory = (days) => {
    setSelectedDuration(days);
  };

  return (
    <>
      <div className="w-100 border rounded shadow-sm p-2 text-white mb-3" style={{ backgroundColor: '#282E3F' }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Login History (Past {selectedDuration} Days)
        </h4>
      </div>
      <div className="d-flex justify-content-end mb-4">
        <Dropdown onSelect={handleDurationSelectForLoginHistory}>
          <Dropdown.Toggle
            id="dropdown-basic"
            className="border-0"
            style={{ backgroundColor: "#282E3F" }}
          >
            Duration: {selectedDuration} Days
          </Dropdown.Toggle>

          <Dropdown.Menu className="text-white" style={{ backgroundColor: '#282E3F' }}>
            <Dropdown.Item eventKey="7" className="text-white">
              Last 7 Days
            </Dropdown.Item>
            <Dropdown.Item eventKey="14" className="text-white">
              Last 14 Days
            </Dropdown.Item>
            <Dropdown.Item eventKey="30" className="text-white">
              Last 30 Days
            </Dropdown.Item>
            <Dropdown.Item eventKey="60" className="text-white">
              Last 60 Days
            </Dropdown.Item>
            <Dropdown.Item eventKey="90" className="text-white">
              Last 90 Days
            </Dropdown.Item>
          </Dropdown.Menu>
        </Dropdown>
      </div>
      <ResponsiveContainer height={300}>
        <BarChart data={loginData} className="me-3">
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} />
          <Tooltip />
          <Bar dataKey="Logins" fill="#458ED9">
            <LabelList dataKey="Logins" position="center" fill="#fff" />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </>
  );
}
