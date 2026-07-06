import React, { Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import { ContactShadows, Float } from "@react-three/drei";
import RobotScene from "./RobotScene";

export default function RobotAvatar({
    speaking = false,
    listening = false,
    height = 460,
    variant = "aria",
}) {
    return (
        <div
            className="relative w-full rounded-2xl overflow-hidden shadow-lg"
            style={{
                height,
                backgroundColor: "#c2ac91ff",
                border: "1px solid #6F5C44",
            }}
        >
            <Canvas
                camera={{ position: [0, 1, 2], fov: 27 }}
                shadows
                gl={{ antialias: true, alpha: true }}
            >
                {/* Lighting */}
                <ambientLight intensity={1} />

                <directionalLight
                    position={[5, 5, 5]}
                    intensity={2}
                    castShadow
                />

                <directionalLight
                    position={[-5, 3, 2]}
                    intensity={0.8}
                />

                <Suspense fallback={null}>
                    {variant === "aria" && (
                        <Float
                            speed={1.2}
                            rotationIntensity={0.08}
                            floatIntensity={0.15}
                        >
                            <RobotScene speaking={speaking} />
                        </Float>
                    )}

                    <ContactShadows
                        position={[0, -1.2, 0]}
                        opacity={0.35}
                        blur={2}
                        scale={8}
                    />
                </Suspense>
            </Canvas>
        </div>
    );
}