import { useState, useEffect, useCallback, useRef } from "react";
import { Form, Spinner } from "react-bootstrap";
import { lazy } from "react";

const StudentResume = lazy(() => import("./StudentResume"));
const KeywordSubscription = lazy(() => import("./KeywordSubscription"));

export default function StudentAdministration({ token, BACKEND_API_URL, email, role, college_id }) {
    return (
        <>
            <StudentResume
                token={token}
                BACKEND_API_URL={BACKEND_API_URL}
                email={email}
                role={role}
            />
            
            <KeywordSubscription
                token={token}
                BACKEND_API_URL={BACKEND_API_URL}
                email={email}
                role={role}
                college_id={college_id}
            />
        </>
    );
}