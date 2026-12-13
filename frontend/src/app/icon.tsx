import { ImageResponse } from "next/og";

export const size = { width: 512, height: 512 };
export const contentType = "image/png";

export default function Icon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: 512,
          height: 512,
          borderRadius: 120,
          background: "linear-gradient(135deg, #1e3a8a 0%, #0f1d4a 100%)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          flexDirection: "column",
        }}
      >
        <div
          style={{
            color: "#fff",
            fontSize: 180,
            fontWeight: 900,
            lineHeight: 1,
            letterSpacing: "-4px",
            fontFamily: "sans-serif",
          }}
        >
          OAB
        </div>
        <div
          style={{
            color: "rgba(255,255,255,0.75)",
            fontSize: 54,
            fontWeight: 700,
            letterSpacing: "6px",
            fontFamily: "sans-serif",
          }}
        >
          FÁCIL
        </div>
      </div>
    ),
    { ...size }
  );
}
