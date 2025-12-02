import { useState, useEffect, useCallback, useRef, lazy } from "react";
import { Form, Spinner } from "react-bootstrap";
import { apiFetch } from "../utils/APIFetcher";

const NoPermission = lazy(() => import("./NoPermission"));

export default function Referrals({ token, BACKEND_API_URL, email, role, user_permissions, no_permission_callback }) {
  const [searchTerm, setSearchTerm] = useState("");
  const [companies, setCompanies] = useState([]);
  const [loadingCompanies, setLoadingCompanies] = useState(false);
  const [selectedCompany, setSelectedCompany] = useState(null);

  const [profiles, setProfiles] = useState([]);
  const [loadingProfiles, setLoadingProfiles] = useState(false);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const observer = useRef();

  // 🔹 Debounced search
  useEffect(() => {
    const delayDebounce = setTimeout(() => {
      if (searchTerm.length >= 3) {
        fetchCompanies(searchTerm);
      } else {
        setCompanies([]);
      }
    }, 1000);

    return () => clearTimeout(delayDebounce);
  }, [searchTerm]);

  const fetchCompanies = async (term) => {
    try {
      setLoadingCompanies(true);
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/companies/search?term=${term}`,
        {
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );
      const data = await res.json();
      setCompanies(data.slice(0, 5)); // limit to 5
    } catch (err) {
      console.error("Error fetching companies:", err);
    } finally {
      setLoadingCompanies(false);
    }
  };

  const fetchProfiles = async (companyId, pageNum) => {
    try {
      setLoadingProfiles(true);
      const res = await apiFetch(
        `${BACKEND_API_URL}/api/companies/${companyId}/referrals?page=${pageNum}&limit=10`,
        {
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email: email, role: role }),
          },
        }
      );
      const data = await res.json();
      if (data.length < 10) setHasMore(false);
      setProfiles((prev) => [...prev, ...data]);
    } catch (err) {
      console.error("Error fetching profiles:", err);
    } finally {
      setLoadingProfiles(false);
    }
  };

  // 🔹 Infinite scroll observer
  const lastProfileRef = useCallback(
    (node) => {
      if (loadingCompanies) return;
      if (observer.current) observer.current.disconnect();
      observer.current = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting && hasMore) {
          setPage((prev) => prev + 1);
        }
      });
      if (node) observer.current.observe(node);
    },
    [loadingCompanies, hasMore]
  );

  const handleProfileClick = async (profile) => {
    try {
      await apiFetch(`${BACKEND_API_URL}/api/companies/${profile._id}/click`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          Key: JSON.stringify({ email: email, role: role }),
        },
      });

      window.open(profile.link, "_blank", "noopener,noreferrer");
    } catch (error) {
      console.error("Error saving job click:", error);
      window.open(profile.link, "_blank", "noopener,noreferrer");
    }
  };


  // 🔹 Load profiles when company or page changes
  useEffect(() => {
    if (selectedCompany) {
      fetchProfiles(selectedCompany._id, page);
    }
  }, [selectedCompany, page]);

  const onlyKeepSelectedCompany = (company) => {
    setCompanies([company]);
  };

  if (!user_permissions.includes("view_referrals")) {
    return <NoPermission action={no_permission_callback} params={""} />;
  }

  return (
    <div>
      <div className="w-100 border rounded shadow-sm p-3 text-white mb-2" style={{ backgroundColor: "#282E3F" }}>
        <h4 className="mb-0" style={{ textAlign: "center" }}>
          Company and Referral Search
        </h4>
      </div>
      {/* Search Bar */}
      <Form.Control
        type="text"
        placeholder="Search for companies... Type at least 3 characters..."
        value={searchTerm}
        onChange={(e) => {
          setProfiles([]);
          setSelectedCompany(null);
          setSearchTerm(e.target.value);
        }}
        className="w-100 mb-3 text-center"
      />

      {/* Companies List */}
      {loadingCompanies && <div className="d-flex flex-wrap w-100 justify-content-center"><Spinner animation="border" /></div>}
      {companies && companies.length === 0 && searchTerm.length >= 3 && (
        <div className="w-100 border rounded shadow-sm text-white mb-2 p-2" style={{ backgroundColor: "#282E3F" }}>
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            No companies found
          </h6>
        </div>
      )}
      {companies && companies.length > 0 && searchTerm.length >= 3 && (
        <div className="w-100 border rounded shadow-sm text-white mb-2 p-2" style={{ backgroundColor: "#282E3F" }}>
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            Here are your search results
          </h6>
        </div>
      )}
      {companies.map((company) => (
        <div key={company._id} className="border rounded mb-2 p-3" style={{ backgroundColor: "#EBECF2" }}>
          <div
            className="d-flex flex-wrap justify-content-between align-items-center"
            style={{ cursor: "pointer" }}
            onClick={() => {
              setSelectedCompany(company);
              onlyKeepSelectedCompany(company);
              setProfiles([]);
              setPage(1);
              setHasMore(true);
            }}
          >
            <h5 className="mb-0">{company.company_name}</h5>
            <div className="d-flex flex-wrap gap-2 mt-3 ms-2 text-small">
              {company.source && (
                <p className="border rounded ps-1 pe-1 bg-primary text-white" style={{ fontWeight: 'bold', fontSize: '0.7em' }}>
                  Source : {company.source}
                </p>
              )}
              {company.employees && (
                <p className="border rounded ps-1 pe-1 bg-secondary text-white" style={{ fontWeight: 'bold', fontSize: '0.7em' }}>
                  Employees : {company.employees}
                </p>
              )}
              {company.followers && (
                <p className="border rounded ps-1 pe-1 bg-success text-white" style={{ fontWeight: 'bold', fontSize: '0.7em' }}>
                  Followers : {company.followers}
                </p>
              )}
              {company.industry && (
                <p className="border rounded ps-1 pe-1 bg-info text-white" style={{ fontWeight: 'bold', fontSize: '0.7em' }}>
                  Industry : {company.industry}
                </p>
              )}
              {company.location && (
                <p className="border rounded ps-1 pe-1 bg-dark text-white" style={{ fontWeight: 'bold', fontSize: '0.7em' }}>
                  Location : {company.location}
                </p>
              )}
            </div>
          </div>
        </div>
      ))}

      {/* Profiles List */}
      {searchTerm.length >= 3 && selectedCompany && profiles.length === 0 && (
        <div className="w-100 border rounded shadow-sm text-white p-2" style={{ backgroundColor: "#282E3F" }}>
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            No profiles found for {selectedCompany.company_name}
          </h6>
        </div>
      )}
      {searchTerm.length >= 3 && selectedCompany && profiles.length > 0 && (
        <div className="w-100 border rounded shadow-sm text-white p-2" style={{ backgroundColor: "#282E3F" }}>
          <h6 className="mb-0" style={{ textAlign: "center" }}>
            Here are the profiles for {selectedCompany.company_name}
          </h6>
        </div>
      )}
      {selectedCompany &&
        profiles.map((profile, index) => (
          <div
            key={profile._id}
            ref={index === profiles.length - 1 ? lastProfileRef : null}
            className="border rounded mt-2 p-3"
            style={{ backgroundColor: "#EBECF2" }}
          >
            <div className="d-flex flex-wrap justify-content-between align-items-center">
              <h6 className="mb-0">{profile.name}</h6>
              <a
                className="badge text-decoration-none"
                style={{ color: "white", cursor: "pointer", backgroundColor: "#282E3F" }}
                onMouseOver={(e) => (e.currentTarget.style.color = "white")}
                onMouseOut={(e) => (e.currentTarget.style.color = "white")}
                onClick={() => handleProfileClick(profile)}
              >
                View Profile
              </a>
            </div>
          </div>
        ))}
      {loadingProfiles && <div className="d-flex flex-wrap w-100 justify-content-center"><Spinner animation="border" /></div>}
      {!hasMore && selectedCompany && (
        <p className="text-center mt-3">No more profiles</p>
      )}
    </div>
  );
}
