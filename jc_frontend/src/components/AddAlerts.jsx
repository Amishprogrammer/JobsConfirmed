import { useState, useCallback, useEffect, useRef } from "react";
import { Modal, Button, Form, Alert, Spinner } from "react-bootstrap";
import { FaTimes } from "react-icons/fa";
import { apiFetch } from "../utils/APIFetcher";

export default function AddAlerts(props) {
  const [showModal, setShowModal] = useState(false);
  const [keyword, setKeyword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const keywordRegex = /^[A-Za-z0-9\s#+.-]+$/;

  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);

  const skipNextEffect = useRef(false);

  function debounce(fn, delay) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), delay);
    };
  }

  // Debounced fetch function
  const fetchKeywords = useCallback(
    debounce(async (term) => {
      if (term.length < 3) return;
      try {
        setLoading(true);
        const res = await apiFetch(
          `${props.BACKEND_API_URL}/api/keywords/search/keywordByTerm?term=${term}`,
          {
            headers: {
              Authorization: `Bearer ${props.token}`,
              Key: JSON.stringify({ email: props.email, role: props.role }),
            },
            method: "GET",
          }
        );
        const data = await res.json();
        setSuggestions(data.keywords || []);
      } catch (err) {
        console.error("Error fetching keywords:", err);
      } finally {
        setLoading(false);
      }
    }, 1000),
    []
  );

  useEffect(() => {
    if (keyword.length < 3) {
      setShowDropdown(false);
      setSuggestions([]);
      return;
    }

    if (skipNextEffect.current) {
      skipNextEffect.current = false;
      return;
    }

    fetchKeywords(keyword);
    setShowDropdown(true);
  }, [keyword, fetchKeywords]);

  const handleSelect = (selectedKeyword) => {
    skipNextEffect.current = true
    setKeyword(selectedKeyword);
    setShowDropdown(false);
  };

  const handleAddKeyword = async () => {
    setMessage("");
    setError("");

    if (!keywordRegex.test(keyword)) {
      setError("Keyword can only contain alphabets, numbers, spaces, # and +.");
      return;
    }

    try {
      // Call API to add keyword
      const response = await apiFetch(
        `${props.BACKEND_API_URL}/api/keywords/add`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${props.token}`,
            Key: JSON.stringify({ email: props.email, role: props.role }),
          },
          body: JSON.stringify({ keyword, collegeId: props.college_id }),
        }
      );

      const data = await response.json();

      if (response.ok) {
        setMessage("Keyword added successfully!");
        setKeyword("");
        // Optionally close modal after delay
        setTimeout(() => {
          setShowModal(false);
          setError("");
          setMessage("");
          setKeyword("");
          props.setReloadKeywords((prev) => prev + 1);
        }, 1500);
      } else {
        setError(data.message || "Failed to add keyword.");
      }
    } catch (err) {
      setError("Something went wrong. Please try again.");
    }
  };

  if (!props.user_permissions.includes("add_keywords")) {
    return null;
  }

  return (
    <div>
      <Button onClick={() => setShowModal(true)} style={{ backgroundColor: '#282E3F', border: 'none' }}>
        + New Alert
      </Button>
      {showModal && (
        <Modal
          show={showModal}
          onHide={() => {
            setShowModal(false);
            setError("");
            setMessage("");
            setKeyword("");
          }}
          backdrop="static"
          keyboard={false}
          centered
        >
          <Modal.Header>
            <Modal.Title>Add a new alert</Modal.Title>
            <FaTimes
              className="ms-auto"
              style={{ cursor: "pointer" }}
              onClick={() => {
                setShowModal(false);
                setError("");
                setMessage("");
                setKeyword("");
              }}
            />
          </Modal.Header>
          <Modal.Body>
            {error && <Alert variant="danger">{error}</Alert>}
            {message && <Alert variant="success">{message}</Alert>}

            <div style={{ position: "relative" }}>
              <Form.Group>
                <Form.Label>Keyword</Form.Label>
                <Form.Control
                  type="text"
                  value={keyword}
                  placeholder="Enter keyword"
                  minLength={3}
                  maxLength={40}
                  onChange={(e) => setKeyword(e.target.value)}
                  autoComplete="off"
                />
              </Form.Group>

              {showDropdown && (
                <div
                  style={{
                    position: "absolute",
                    zIndex: 10,
                    background: "white",
                    border: "1px solid #ccc",
                    borderRadius: "4px",
                    width: "100%",
                    maxHeight: "200px",
                    overflowY: "auto",
                  }}
                >
                  {loading && (
                    <div className="p-2 text-center">
                      <Spinner size="sm" animation="border" /> Loading...
                    </div>
                  )}

                  {!loading && (
                    <>
                      <div
                        className="p-2 dropdown-item"
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSelect(keyword)}
                      >
                        Add “<strong>{keyword}</strong>”
                      </div>
                      {suggestions.map((s, idx) => (
                        <div
                          key={idx}
                          className="p-2 dropdown-item"
                          style={{ cursor: "pointer" }}
                          onClick={() => handleSelect(s.keyword)}
                        >
                          {s.keyword}
                        </div>
                      ))}
                    </>
                  )}
                </div>
              )}
            </div>
          </Modal.Body>
          <Modal.Footer>
            <Button
              variant="secondary"
              onClick={() => {
                setShowModal(false);
                setError("");
                setMessage("");
                setKeyword("");
              }}
            >
              Close
            </Button>
            <Button onClick={handleAddKeyword} style={{ backgroundColor: '#282E3F', border: 'none' }}>
              Add
            </Button>
          </Modal.Footer>
        </Modal>
      )}
    </div>
  );
}
