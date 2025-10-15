import React from "react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";

export default function NotFound() {
  const navigate = useNavigate();

  return (
    <div className="relative flex flex-col items-center justify-center min-h-screen bg-gradient-to-br from-gray-900 via-gray-950 to-black text-gray-100 overflow-hidden">
      {/* Neon glow background orbs */}
      <motion.div
        className="absolute w-[400px] h-[400px] rounded-full bg-purple-500 opacity-20 blur-[120px] top-10 left-10"
        animate={{
          x: [0, 40, 0],
          y: [0, 30, 0],
        }}
        transition={{
          duration: 12,
          repeat: Infinity,
          ease: "easeInOut",
        }}
      />
      <motion.div
        className="absolute w-[500px] h-[500px] rounded-full bg-indigo-500 opacity-20 blur-[140px] bottom-10 right-10"
        animate={{
          x: [0, -40, 0],
          y: [0, -30, 0],
        }}
        transition={{
          duration: 14,
          repeat: Infinity,
          ease: "easeInOut",
        }}
      />

      {/* Floating stars / particles */}
      {[...Array(25)].map((_, i) => (
        <motion.div
          key={i}
          className="absolute w-1 h-1 bg-white rounded-full opacity-60"
          style={{
            top: `${Math.random() * 100}%`,
            left: `${Math.random() * 100}%`,
          }}
          animate={{
            opacity: [0.3, 1, 0.3],
            y: [0, -10, 0],
          }}
          transition={{
            duration: 3 + Math.random() * 2,
            repeat: Infinity,
            delay: Math.random() * 2,
          }}
        />
      ))}

      {/* Glassmorphic 404 card */}
      <motion.div
        initial={{ opacity: 0, scale: 0.8, y: 50 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        className="z-10 flex flex-col items-center bg-white/10 backdrop-blur-xl border border-white/10 rounded-3xl p-10 md:p-16 shadow-2xl"
      >
        {/* 404 Number */}
        <motion.h1
          initial={{ textShadow: "0 0 0px #a855f7" }}
          animate={{
            textShadow: [
              "0 0 10px #a855f7",
              "0 0 20px #6366f1",
              "0 0 10px #a855f7",
            ],
          }}
          transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
          className="text-[120px] md:text-[160px] font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-indigo-400"
        >
          404
        </motion.h1>

        {/* Subtitle */}
        <p className="text-2xl md:text-3xl font-semibold mb-4 text-gray-200">
          Lost in the void
        </p>

        {/* Description */}
        <p className="text-gray-400 text-center max-w-md mb-8">
          Looks like this page drifted away into another galaxy.  
          Let’s bring you back to reality.
        </p>

        {/* Button */}
        <motion.button
          whileHover={{
            scale: 1.05,
            boxShadow: "0 0 20px rgba(139,92,246,0.8)",
          }}
          whileTap={{ scale: 0.95 }}
          onClick={() => navigate("/")}
          className="px-8 py-3 bg-gradient-to-r from-purple-600 to-indigo-600 rounded-full text-white font-medium shadow-md hover:shadow-purple-500/30 transition-all duration-300"
        >
          Take Me Home
        </motion.button>
      </motion.div>
    </div>
  );
}
