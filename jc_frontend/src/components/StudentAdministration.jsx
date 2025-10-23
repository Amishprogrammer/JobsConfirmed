import { useState, useEffect, useCallback, useRef } from "react";
import { Form, Spinner } from "react-bootstrap";
import { lazy } from "react";

const StudentResume = lazy(() => import("./StudentResume"));
const KeywordSubscription = lazy(() => import("./KeywordSubscription"));
const LinkedInCredential = lazy(() => import("./LinkedInCredential"));

export default function StudentAdministration({
  token,
  BACKEND_API_URL,
  email,
  role,
  college_id,
}) {
  return (
    <>
      <KeywordSubscription
        token={token}
        BACKEND_API_URL={BACKEND_API_URL}
        email={email}
        role={role}
        college_id={college_id}
      />
      <StudentResume
        token={token}
        BACKEND_API_URL={BACKEND_API_URL}
        email={email}
        role={role}
        college_id={college_id}
      />
      <LinkedInCredential
        token={token}
        BACKEND_API_URL={BACKEND_API_URL}
        email={email}
        role={role}
        college_id={college_id}
      />
    </>
  );
}
