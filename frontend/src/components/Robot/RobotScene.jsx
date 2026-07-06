import React, { useEffect, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { useGLTF, useAnimations } from "@react-three/drei";

export default function RobotScene({ speaking = true, ...props }) {
    const group = useRef();
    const mouthRef = useRef();
    const eyesRef = useRef();

    // Blinking timers
    const blinkTimer = useRef(Math.random() * 2 + 2);
    const blinkProgress = useRef(-1);

    // Load model
    const { scene, animations } = useGLTF("/models/robot_mini.glb");

    // Clone the scene so multiple instances don't fight over it
    const clonedScene = React.useMemo(() => scene.clone(), [scene]);

    // Filter out the GLB animation for the eyes scale so it doesn't fight our script
    const modifiedAnimations = React.useMemo(() => {
        return animations ? animations.map(clip => {
            const cloned = clip.clone();
            cloned.tracks = cloned.tracks.filter(track => !track.name.includes("Eyes.scale"));
            return cloned;
        }) : [];
    }, [animations]);

    // Play idle animation
    const { actions } = useAnimations(modifiedAnimations, group);

    useEffect(() => {
        if (!actions) return;

        const firstAnimation = Object.values(actions)[0];

        if (firstAnimation) {
            firstAnimation.reset();
            firstAnimation.fadeIn(0.5);
            firstAnimation.play();
        }
    }, [actions]);

    // Find mouth and eyes
    useEffect(() => {
        clonedScene.traverse((child) => {
            if (child.name === "Mouth_Blue_Light_0") {
                mouthRef.current = child.parent;
            }
            if (child.name === "Eyes_Blue_Light_0") {
                eyesRef.current = child.parent; // Target the parent group "Eyes" to scale eyes assembly
            }
        });
    }, [clonedScene]);

    // Test animation (VERY exaggerated) + Blinking
    useFrame((state, delta) => {
        const t = state.clock.elapsedTime;

        // Mouth scaling
        if (mouthRef.current) {
            const value = 0.2 + Math.abs(Math.sin(t * 18)) * 2.8;
            mouthRef.current.scale.set(1, value, 1);
        }

        // Blinking logic
        if (eyesRef.current) {
            const defaultEyeScaleY = 8; // Taller eyes height
            const duration = 0.15; // 150ms blink
            if (blinkProgress.current >= 0) {
                blinkProgress.current += delta;
                if (blinkProgress.current >= duration) {
                    blinkProgress.current = -1;
                    eyesRef.current.scale.y = defaultEyeScaleY;
                } else {
                    const p = blinkProgress.current / duration;
                    const scaleY = Math.sin(p * Math.PI);
                    // Smoothly transition from defaultEyeScaleY down to 0.05
                    eyesRef.current.scale.y = defaultEyeScaleY - scaleY * (defaultEyeScaleY - 0.05);
                }
            } else {
                eyesRef.current.scale.y = defaultEyeScaleY;
                blinkTimer.current -= delta;
                if (blinkTimer.current <= 0) {
                    blinkTimer.current = Math.random() * 3 + 2.5; // Next blink in 2.5 to 5.5s
                    blinkProgress.current = 0;
                }
            }
        }
    });

    return (
        <group
            ref={group}
            position={[0, -0.65, 0]}
            scale={1.25}
            {...props}
        >
            <primitive object={clonedScene} />
        </group>
    );
}

useGLTF.preload("/models/robot_mini.glb");