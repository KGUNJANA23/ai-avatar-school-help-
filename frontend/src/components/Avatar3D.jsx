import React from "react";
import RobotAvatar from "./Robot/RobotAvatar";

export const AVATAR_VARIANTS = {
  aria:  { skin: "#f3c9a8", hair: "#3b2a1d", lips: "#c97862", eye: "#386b5e", outfit: "#0d5050", name: "Aria",  role: "Admissions Liaison", lang: "EN \u2022 ES \u2022 HI \u2022 ZH" },
  kai:   { skin: "#e0b48c", hair: "#1d2438", lips: "#a85a4a", eye: "#2a4a7a", outfit: "#1f3a5f", name: "Kai",   role: "Helpdesk Specialist", lang: "EN \u2022 FR \u2022 AR \u2022 DE" },
  maya:  { skin: "#d29d75", hair: "#2a1a14", lips: "#b35d4a", eye: "#5a3a1f", outfit: "#7a3a16", name: "Maya",  role: "Financial Aid Advisor", lang: "EN \u2022 PT \u2022 SW \u2022 BN" },
  iris:  { skin: "#f5d3b0", hair: "#5a3924", lips: "#c66a52", eye: "#3a5a3a", outfit: "#3a5a3a", name: "Iris",  role: "Alumni & Outreach", lang: "EN \u2022 JA \u2022 KO \u2022 IT" }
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