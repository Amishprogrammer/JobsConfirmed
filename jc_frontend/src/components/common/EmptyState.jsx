import React from "react";
import { Button } from "react-bootstrap";

export default function EmptyState({
  icon: Icon,
  title,
  body,
  ctaLabel,
  onCta,
  ctaHref,
}) {
  return (
    <div className="text-center py-5 px-3">
      {Icon ? (
        <div
          className="d-inline-flex align-items-center justify-content-center mb-3"
          style={{
            width: 64,
            height: 64,
            borderRadius: "50%",
            background: "var(--jc-neutral, #EBECF2)",
            color: "var(--jc-navy, #282E3F)",
          }}
        >
          <Icon size={28} />
        </div>
      ) : null}
      {title ? <h4 className="fw-bold mb-2">{title}</h4> : null}
      {body ? (
        <p className="text-secondary mb-4" style={{ maxWidth: 480, margin: "0 auto" }}>
          {body}
        </p>
      ) : null}
      {ctaLabel ? (
        ctaHref ? (
          <Button href={ctaHref} className="jc-btn-primary px-4">
            {ctaLabel}
          </Button>
        ) : (
          <Button onClick={onCta} className="jc-btn-primary px-4">
            {ctaLabel}
          </Button>
        )
      ) : null}
    </div>
  );
}
