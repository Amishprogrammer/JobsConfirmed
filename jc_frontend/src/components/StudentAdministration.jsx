import { useState, useEffect, useCallback, useRef } from "react";
import { Form, Spinner } from "react-bootstrap";
import KeywordSubscription from "./KeywordSubscription";

export default function StudentAdministration({ token, BACKEND_API_URL, email, role, college_id }) {
    return (
        <>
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