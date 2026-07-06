import React from "react";
import RobotAvatar from "./Robot/RobotAvatar";

export const AVATAR_VARIANTS = {
  aria: { skin: "#f3c9a8", hair: "#3b2a1d", lips: "#c97862", eye: "#386b5e", outfit: "#0d5050", name: "Aria", role: "Admissions Liaison", lang: "EN • ES • HI • ZH" },
  kai: { skin: "#e0b48c", hair: "#1d2438", lips: "#a85a4a", eye: "#2a4a7a", outfit: "#1f3a5f", name: "Kai", role: "Helpdesk Specialist", lang: "EN • FR • AR • DE" }
};

export default function Avatar3D({
  speaking = false,
  listening = false,
  amplitude,
  height = 460,
  ...props
}) {
  return (
    <RobotAvatar
      speaking={speaking}
      listening={listening}
      amplitude={amplitude}
      height={height}
      {...props}
    />
  );
}