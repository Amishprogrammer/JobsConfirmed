import React, { useEffect, useState } from "react";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

const COLORS = ["#458ED9", "#28a745", "#ffc107", "#dc3545", "#6f42c1"];

export default function KeywordJobClicksChart({
  BACKEND_API_URL,
  token,
  email,
  role,
}) {
  const [data, setData] = useState({ top5: [], rest: [] });
  const collegeId = localStorage.getItem("college_id");
  useEffect(() => {
    const fetchKeywordClicks = async () => {
      try {
        const res = await fetch(
          `${BACKEND_API_URL}/api/metrics/${collegeId}/jobs/keyword-clicks`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
              Key: JSON.stringify({ email: email, role: role }),
            },
          }
        );
        const json = await res.json();
        setData(json);
      } catch (err) {
        console.error("Error fetching keyword job clicks:", err);
      }
    };

    fetchKeywordClicks();
  }, [BACKEND_API_URL, token]);

  return (
    <>
      <div className="w-100 border rounded shadow-sm p-2 text-white mt-3 mb-3" style={{ backgroundColor: '#282E3F' }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Most Clicked Job Keywords
        </h4>
      </div>
      <ResponsiveContainer width="100%" height={350}>
        <PieChart>
          <Pie
            data={data.top5}
            dataKey="count"
            nameKey="keyword"
            cx="50%"
            cy="50%"
            outerRadius={100}
            fill="#007bff"
            label
          >
            {data.top5.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={COLORS[index % COLORS.length]}
              />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>

      {data.rest.length > 0 && (
        <div className="m-4">
          <table className="table table-light table-striped">
            <thead className="table-dark">
              <tr >
                <th>Keyword</th>
                <th>Job Views</th>
              </tr>
            </thead>
            <tbody>
              {[...data.top5, ...data.rest].map((item) => (
                <tr key={item._id}>
                  <td>{item.keyword}</td>
                  <td>{item.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
