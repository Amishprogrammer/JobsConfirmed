import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LabelList,
} from "recharts";

export default function DailyLoginBarChart({
  BACKEND_API_URL,
  token,
  email,
  role,
}) {
  const [loginData, setLoginData] = useState([]);
  const collegeId = localStorage.getItem("college_id");
  useEffect(() => {
    const fetchLoginMetrics = async () => {
      try {
        const res = await fetch(
          `${BACKEND_API_URL}/api/metrics/${collegeId}/students/daily-logins`,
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
  }, [BACKEND_API_URL, token, email, role]);

  return (
    <>
      <div className="w-100 border rounded shadow-sm p-2 text-white mb-3" style={{ backgroundColor: '#282E3F' }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Login History (Past {Math.min(loginData.length, 30)} Days)
        </h4>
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
