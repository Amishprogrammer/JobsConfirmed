import React from "react";

export default function Skeleton({
  width = "100%",
  height = "16px",
  radius = "6px",
  className = "",
  style = {},
}) {
  return (
    <span
      aria-hidden="true"
      className={`jc-skeleton ${className}`}
      style={{
        display: "inline-block",
        width,
        height,
        borderRadius: radius,
        ...style,
      }}
    />
  );
}
