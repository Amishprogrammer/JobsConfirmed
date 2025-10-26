import {
  useRef,
  useEffect,
  useState,
  forwardRef,
  useImperativeHandle,
} from "react";
import { Button } from "react-bootstrap";
import { FiRefreshCw } from "react-icons/fi";

const CaptchaCanvas = forwardRef(
  ({ onChange, width = 120, height = 40 }, ref) => {
    const canvasRef = useRef(null);
    const [captcha, setCaptcha] = useState("");

    const generateCaptcha = () => {
      const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789";
      return Array.from(
        { length: 6 },
        () => chars[Math.floor(Math.random() * chars.length)]
      ).join("");
    };

    const drawCaptcha = (text) => {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext("2d");

      ctx.fillStyle = "#f5f5f5";
      ctx.fillRect(0, 0, width, height);

      const FONTS = [
        "Comic Sans MS",
        "Impact",
        "Courier New",
        "Times New Roman",
        "Verdana",
      ];

      ctx.font = `20px ${FONTS[Math.floor(Math.random() * FONTS.length)]}`;
      ctx.fillStyle = "#000";
      ctx.textBaseline = "middle";
      ctx.fillText(text, 10, height / 2);

      // add lines
      for (let i = 0; i < 3; i++) {
        ctx.strokeStyle = "#ccc";
        ctx.beginPath();
        ctx.moveTo(Math.random() * width, Math.random() * height);
        ctx.lineTo(Math.random() * width, Math.random() * height);
        ctx.stroke();
      }
      // add dots
      for (let i = 0; i < 20; i++) {
        ctx.fillStyle = "#888";
        ctx.beginPath();
        ctx.arc(
          Math.random() * width,
          Math.random() * height,
          1,
          0,
          2 * Math.PI
        );
        ctx.fill();
      }
    };

    const regenerate = () => {
      const text = generateCaptcha();
      setCaptcha(text);
      drawCaptcha(text);
      onChange(text);
    };

    useImperativeHandle(ref, () => ({
      regenerate,
      getCaptcha: () => captcha,
    }));

    useEffect(() => {
      regenerate();
    }, []);

    return (
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 8,
          marginBottom: 8,
        }}
      >
        <canvas
          ref={canvasRef}
          width={width}
          height={height}
          style={{ cursor: "pointer", display: "block" }}
          onClick={regenerate}
          aria-label="Captcha image. Click to refresh."
        />
        <div style={{ display: "flex", gap: 8 }}>
          <Button size="sm" onClick={() => regenerate()} style={{ backgroundColor: '#282E3F', border: 'none' }}>
            <FiRefreshCw />
          </Button>
        </div>
      </div>
    );
  }
);

export default CaptchaCanvas;
