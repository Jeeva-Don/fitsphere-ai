// =====================================================================
// FitSphere AI - Camera Workout Tracker
// Uses MediaPipe Pose (runs entirely client-side in the browser) to
// detect body landmarks, calculate joint angles, count exercise reps,
// score form quality, and produce a full session report.
// =====================================================================

(function () {
    "use strict";

    // ---------------- DOM refs ----------------
    const videoEl = document.getElementById("inputVideo");
    const canvasEl = document.getElementById("outputCanvas");
    const canvasCtx = canvasEl.getContext("2d");
    const startBtn = document.getElementById("startCameraBtn");
    const endBtn = document.getElementById("endSessionBtn");
    const repOverlay = document.getElementById("repOverlay");
    const repCountEl = document.getElementById("repCount");
    const repExerciseLabelEl = document.getElementById("repExerciseLabel");
    const formOverlay = document.getElementById("formOverlay");
    const cameraPlaceholder = document.getElementById("cameraPlaceholder");
    const loadingModel = document.getElementById("loadingModel");
    const sessionTimerEl = document.getElementById("sessionTimer");
    const liveTallyList = document.getElementById("liveTallyList");
    const exerciseButtons = document.querySelectorAll(".exercise-select-btn");

    // ---------------- Exercise definitions ----------------
    // Each exercise tracks a primary angle (e.g. elbow or knee angle) and
    // transitions between "up" and "down" states. A full up->down->up
    // cycle (or down->up->down, depending on exercise) counts as 1 rep.
    const EXERCISES = {
        pushup: {
            label: "Push-Ups",
            icon: "fa-person",
            calPerRep: 0.35,
            // Track elbow angle: down ~ <90deg, up ~ >160deg
            downThreshold: 95,
            upThreshold: 160,
            joints: ["LEFT_SHOULDER", "LEFT_ELBOW", "LEFT_WRIST"],
            goodFormCheck: (angles) => angles.hipAngle === null || angles.hipAngle > 150, // body should stay straight
        },
        squat: {
            label: "Squats",
            icon: "fa-person-walking",
            calPerRep: 0.4,
            downThreshold: 100,
            upThreshold: 165,
            joints: ["LEFT_HIP", "LEFT_KNEE", "LEFT_ANKLE"],
            goodFormCheck: (angles) => true,
        },
        bicep_curl: {
            label: "Bicep Curls",
            icon: "fa-dumbbell",
            calPerRep: 0.15,
            downThreshold: 150, // arm extended
            upThreshold: 55,    // arm curled - note: inverted logic handled below
            inverted: true,
            joints: ["LEFT_SHOULDER", "LEFT_ELBOW", "LEFT_WRIST"],
            goodFormCheck: (angles) => true,
        },
        jumping_jack: {
            label: "Jumping Jacks",
            icon: "fa-bolt",
            calPerRep: 0.3,
            // Uses wrist-to-shoulder distance + ankle spread instead of a single angle
            custom: "jumpingjack",
            goodFormCheck: (angles) => true,
        },
    };

    // ---------------- State ----------------
    let currentExercise = "pushup";
    let pose = null;
    let camera = null;
    let cameraActive = false;
    let sessionStartTime = null;
    let timerInterval = null;

    // Per-exercise rep tracking state
    const sessionData = {}; // { pushup: { reps, goodForm, badForm, repDurations: [], lastRepTime } }
    let repStage = "up"; // up / down state machine per current exercise (reset per exercise switch)
    let lastRepStartTime = null;

    function initSessionDataFor(exKey) {
        if (!sessionData[exKey]) {
            sessionData[exKey] = { reps: 0, goodForm: 0, badForm: 0, repDurations: [], lastRepTime: null };
        }
    }

    // ---------------- Utility: angle calculation ----------------
    function calcAngle(a, b, c) {
        // Angle at point b, formed by points a-b-c (2D, using x/y only)
        const radians = Math.atan2(c.y - b.y, c.x - b.x) - Math.atan2(a.y - b.y, a.x - b.x);
        let angle = Math.abs((radians * 180.0) / Math.PI);
        if (angle > 180) angle = 360 - angle;
        return angle;
    }

    const LM = {
        NOSE: 0,
        LEFT_SHOULDER: 11, RIGHT_SHOULDER: 12,
        LEFT_ELBOW: 13, RIGHT_ELBOW: 14,
        LEFT_WRIST: 15, RIGHT_WRIST: 16,
        LEFT_HIP: 23, RIGHT_HIP: 24,
        LEFT_KNEE: 25, RIGHT_KNEE: 26,
        LEFT_ANKLE: 27, RIGHT_ANKLE: 28,
    };

    function getPoint(landmarks, idx) {
        const lm = landmarks[idx];
        if (!lm || lm.visibility < 0.4) return null;
        return { x: lm.x, y: lm.y };
    }

    // ---------------- Rep counting logic ----------------
    function processExercise(landmarks) {
        const exKey = currentExercise;
        const ex = EXERCISES[exKey];
        initSessionDataFor(exKey);

        if (ex.custom === "jumpingjack") {
            return processJumpingJack(landmarks);
        }

        const [p1Name, p2Name, p3Name] = ex.joints;
        const p1 = getPoint(landmarks, LM[p1Name]);
        const p2 = getPoint(landmarks, LM[p2Name]);
        const p3 = getPoint(landmarks, LM[p3Name]);

        if (!p1 || !p2 || !p3) {
            setFormFeedback("Move into camera view", "neutral");
            return;
        }

        const angle = calcAngle(p1, p2, p3);

        // Hip angle for push-up form check (shoulder-hip-ankle alignment)
        let hipAngle = null;
        const shoulder = getPoint(landmarks, LM.LEFT_SHOULDER);
        const hip = getPoint(landmarks, LM.LEFT_HIP);
        const ankle = getPoint(landmarks, LM.LEFT_ANKLE);
        if (shoulder && hip && ankle) {
            hipAngle = calcAngle(shoulder, hip, ankle);
        }

        const data = sessionData[exKey];

        if (ex.inverted) {
            // Bicep curl: "down" = arm extended (large angle), "up" = arm curled (small angle)
            if (angle > ex.downThreshold) {
                if (repStage === "down_curl") {
                    finalizeRep(exKey, ex, { hipAngle });
                }
                repStage = "up_curl";
                setFormFeedback("Curl up", "neutral");
            } else if (angle < ex.upThreshold && repStage === "up_curl") {
                repStage = "down_curl";
                if (!lastRepStartTime) lastRepStartTime = Date.now();
                setFormFeedback("Good curl!", "good");
            }
        } else {
            // Standard: "down" = small angle (bent), "up" = large angle (extended)
            if (angle < ex.downThreshold) {
                if (repStage === "up") {
                    repStage = "down";
                    lastRepStartTime = Date.now();
                    setFormFeedback("Good depth!", "good");
                }
            } else if (angle > ex.upThreshold) {
                if (repStage === "down") {
                    finalizeRep(exKey, ex, { hipAngle });
                    repStage = "up";
                } else if (repStage !== "down") {
                    repStage = "up";
                }
            }
        }
    }

    function processJumpingJack(landmarks) {
        const exKey = "jumping_jack";
        initSessionDataFor(exKey);
        const lWrist = getPoint(landmarks, LM.LEFT_WRIST);
        const rWrist = getPoint(landmarks, LM.RIGHT_WRIST);
        const lShoulder = getPoint(landmarks, LM.LEFT_SHOULDER);
        const lAnkle = getPoint(landmarks, LM.LEFT_ANKLE);
        const rAnkle = getPoint(landmarks, LM.RIGHT_ANKLE);

        if (!lWrist || !rWrist || !lShoulder || !lAnkle || !rAnkle) {
            setFormFeedback("Move into camera view", "neutral");
            return;
        }

        const armsUp = lWrist.y < lShoulder.y && rWrist.y < lShoulder.y;
        const legsSpread = Math.abs(lAnkle.x - rAnkle.x) > 0.22;
        const isOpen = armsUp && legsSpread;

        if (isOpen) {
            if (repStage === "closed") {
                lastRepStartTime = lastRepStartTime || Date.now();
            }
            repStage = "open";
            setFormFeedback("Arms & legs out!", "good");
        } else {
            if (repStage === "open") {
                finalizeRep(exKey, EXERCISES.jumping_jack, { hipAngle: null });
            }
            repStage = "closed";
        }
    }

    function finalizeRep(exKey, exDef, angles) {
        const data = sessionData[exKey];
        const isGoodForm = exDef.goodFormCheck(angles);

        data.reps += 1;
        if (isGoodForm) data.goodForm += 1; else data.badForm += 1;

        if (lastRepStartTime) {
            const duration = (Date.now() - lastRepStartTime) / 1000;
            data.repDurations.push(duration);
            lastRepStartTime = null;
        }

        repCountEl.textContent = data.reps;
        repCountEl.classList.add("animate__animated");
        setFormFeedback(isGoodForm ? "Great rep! ✓" : "Watch your form", isGoodForm ? "good" : "bad");
        updateLiveTally();
    }

    function setFormFeedback(text, type) {
        formOverlay.textContent = text;
        formOverlay.classList.remove("d-none", "good", "bad");
        if (type === "good") formOverlay.classList.add("good");
        if (type === "bad") formOverlay.classList.add("bad");
    }

    function updateLiveTally() {
        const keys = Object.keys(sessionData).filter((k) => sessionData[k].reps > 0);
        if (keys.length === 0) {
            liveTallyList.innerHTML = '<p class="text-muted small mb-0">No reps detected yet. Get into position!</p>';
            return;
        }
        liveTallyList.innerHTML = keys
            .map((k) => {
                const d = sessionData[k];
                const label = EXERCISES[k].label;
                return `<div class="exercise-tally">
                    <span class="fw-600">${label}</span>
                    <span class="badge bg-soft-primary text-primary-fs fs-6">${d.reps} reps</span>
                </div>`;
            })
            .join("");
    }

    // ---------------- MediaPipe Pose setup ----------------
    function initPose() {
        pose = new Pose({
            locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`,
        });
        pose.setOptions({
            modelComplexity: 1,
            smoothLandmarks: true,
            enableSegmentation: false,
            minDetectionConfidence: 0.6,
            minTrackingConfidence: 0.6,
        });
        pose.onResults(onPoseResults);
    }

    function onPoseResults(results) {
        canvasEl.width = videoEl.videoWidth || 640;
        canvasEl.height = videoEl.videoHeight || 480;

        canvasCtx.save();
        canvasCtx.clearRect(0, 0, canvasEl.width, canvasEl.height);

        if (results.poseLandmarks) {
            if (window.drawConnectors && window.POSE_CONNECTIONS) {
                drawConnectors(canvasCtx, results.poseLandmarks, POSE_CONNECTIONS, { color: "#00e0a4", lineWidth: 3 });
                drawLandmarks(canvasCtx, results.poseLandmarks, { color: "#6c5ce7", lineWidth: 1, radius: 3 });
            }
            processExercise(results.poseLandmarks);
        } else {
            setFormFeedback("No person detected", "neutral");
        }
        canvasCtx.restore();
    }

    // ---------------- Camera control ----------------
    async function startCamera() {
        loadingModel.classList.remove("d-none");
        cameraPlaceholder.classList.add("d-none");

        try {
            if (!pose) initPose();

            camera = new Camera(videoEl, {
                onFrame: async () => {
                    await pose.send({ image: videoEl });
                },
                width: 640,
                height: 480,
            });

            await camera.start();
            cameraActive = true;
            loadingModel.classList.add("d-none");
            repOverlay.classList.remove("d-none");
            formOverlay.classList.remove("d-none");
            startBtn.classList.add("d-none");
            endBtn.classList.remove("d-none");

            sessionStartTime = Date.now();
            startTimer();
            updateLiveTally();
        } catch (err) {
            loadingModel.classList.add("d-none");
            cameraPlaceholder.classList.remove("d-none");
            cameraPlaceholder.innerHTML = `
                <i class="fa-solid fa-triangle-exclamation fs-1 mb-3 text-warning"></i>
                <h5 class="fw-700">Camera access denied</h5>
                <p class="text-muted">Please allow camera access in your browser settings and try again.</p>`;
            console.error("Camera error:", err);
        }
    }

    function startTimer() {
        timerInterval = setInterval(() => {
            const elapsed = Math.floor((Date.now() - sessionStartTime) / 1000);
            const mins = String(Math.floor(elapsed / 60)).padStart(2, "0");
            const secs = String(elapsed % 60).padStart(2, "0");
            sessionTimerEl.textContent = `${mins}:${secs}`;
        }, 1000);
    }

    function stopCamera() {
        if (camera) camera.stop();
        if (timerInterval) clearInterval(timerInterval);
        cameraActive = false;
    }

    // ---------------- Session end & report ----------------
    async function endSession() {
        const durationSeconds = sessionStartTime ? Math.floor((Date.now() - sessionStartTime) / 1000) : 0;
        stopCamera();

        const exercisesPayload = Object.keys(sessionData)
            .filter((k) => sessionData[k].reps > 0)
            .map((k) => {
                const d = sessionData[k];
                const avgDuration = d.repDurations.length
                    ? d.repDurations.reduce((a, b) => a + b, 0) / d.repDurations.length
                    : 0;
                return {
                    name: EXERCISES[k].label,
                    reps: d.reps,
                    good_form: d.goodForm,
                    bad_form: d.badForm,
                    avg_duration: Math.round(avgDuration * 10) / 10,
                    calories: Math.round(d.reps * EXERCISES[k].calPerRep * 10) / 10,
                };
            });

        if (exercisesPayload.length === 0) {
            alert("No reps were tracked in this session. Try again and make sure you're fully visible in frame.");
            resetUI();
            return;
        }

        endBtn.disabled = true;
        endBtn.textContent = "Saving report...";

        try {
            const res = await fetch("/api/workout-session/save", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ duration_seconds: durationSeconds, exercises: exercisesPayload }),
            });
            const data = await res.json();
            if (res.ok && data.session_id) {
                window.location.href = `/workout-tracker/report/${data.session_id}`;
            } else {
                alert("Could not save session. Please try again.");
                resetUI();
            }
        } catch (e) {
            alert("Network error while saving session.");
            resetUI();
        }
    }

    function resetUI() {
        endBtn.disabled = false;
        endBtn.innerHTML = '<i class="fa-solid fa-flag-checkered me-2"></i>End Session & Get Report';
        startBtn.classList.remove("d-none");
        endBtn.classList.add("d-none");
        repOverlay.classList.add("d-none");
        formOverlay.classList.add("d-none");
        cameraPlaceholder.classList.remove("d-none");
        repCountEl.textContent = "0";
    }

    // ---------------- Exercise switching ----------------
    exerciseButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            exerciseButtons.forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            currentExercise = btn.getAttribute("data-exercise");
            repExerciseLabelEl.textContent = EXERCISES[currentExercise].label;
            initSessionDataFor(currentExercise);
            repCountEl.textContent = sessionData[currentExercise].reps;
            repStage = "up";
            lastRepStartTime = null;
        });
    });

    // ---------------- Wire up buttons ----------------
    startBtn.addEventListener("click", startCamera);
    endBtn.addEventListener("click", endSession);

    // Stop camera if user navigates away
    window.addEventListener("beforeunload", () => {
        if (cameraActive) stopCamera();
    });
})();
