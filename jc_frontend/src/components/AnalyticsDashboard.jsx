import { lazy } from "react";
import { Button } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";

const DailyLoginsChart = lazy(() =>
  import("./pictorial_components/DailyLoginsChart")
);
const KeywordJobClicksChart = lazy(() =>
  import("./pictorial_components/KeywordJobClicksChart")
);

export default function AnalyticsDashboard({
  onBack,
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
  user_permissions,
}) {
  return (
    <div>
      <Button onClick={onBack} className="mb-3" style={{ backgroundColor: '#282E3F', border: 'none' }}>
        <FaArrowLeft className="me-2" /> Back
      </Button>

      <DailyLoginsChart
        BACKEND_API_URL={BACKEND_API_URL}
        token={token}
        email={email}
        role={role}
        college_id={college_id}
      />
      <KeywordJobClicksChart
        BACKEND_API_URL={BACKEND_API_URL}
        token={token}
        email={email}
        role={role}
        college_id={college_id}
      />
    </div>
  );
}
