import { lazy, Suspense } from "react";
import { Button, Spinner } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";

const CollegeSummaryCards = lazy(() =>
  import("./pictorial_components/CollegeSummaryCards")
);
const BranchOverviewTable = lazy(() =>
  import("./pictorial_components/BranchOverviewTable")
);
const PlacementFunnelChart = lazy(() =>
  import("./pictorial_components/PlacementFunnelChart")
);
const BranchComparisonChart = lazy(() =>
  import("./pictorial_components/BranchComparisonChart")
);
const DailyLoginsChart = lazy(() =>
  import("./pictorial_components/DailyLoginsChart")
);
const KeywordJobClicksChart = lazy(() =>
  import("./pictorial_components/KeywordJobClicksChart")
);

export default function TeamAnalytics({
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
        <BranchOverviewTable {...props} />
        <div className="row g-3">
          <div className="col-12 col-lg-6">
            <PlacementFunnelChart {...props} />
          </div>
          <div className="col-12 col-lg-6">
            <BranchComparisonChart {...props} />
          </div>
        </div>
        <DailyLoginsChart {...props} />
        <KeywordJobClicksChart {...props} />
      </Suspense>
    </div>
  );
}
