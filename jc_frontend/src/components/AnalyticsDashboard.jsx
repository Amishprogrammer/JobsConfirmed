import { lazy, Suspense } from "react";
import { Button, Spinner } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";

const CollegeSummaryCards = lazy(() =>
  import("./pictorial_components/CollegeSummaryCards")
);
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
}) {
  const props = { BACKEND_API_URL, token, email, role, college_id };
  return (
    <div>
      <Button onClick={onBack} className="mb-3" style={{ backgroundColor: "#282E3F", border: "none" }}>
        <FaArrowLeft className="me-2" /> Back
      </Button>

      <Suspense
        fallback={
          <div className="text-center py-5">
            <Spinner animation="border" />
          </div>
        }
      >
        <CollegeSummaryCards {...props} />
        <DailyLoginsChart {...props} />
        <KeywordJobClicksChart {...props} />
      </Suspense>
    </div>
  );
}
