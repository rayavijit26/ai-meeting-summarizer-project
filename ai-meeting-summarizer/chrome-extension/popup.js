let mediaRecorder;
let chunks = [];
let stream = null;

document.getElementById("start").onclick = async () => {
    try {
        const email = document.getElementById("email").value.trim();
        if (!email) {
            alert("Please enter your email.");
            return;
        }

        // ✔ 100% Chrome-supported function
        stream = await navigator.mediaDevices.getDisplayMedia({
            video: true,     // REQUIRED by Chrome to show the dialog
            audio: true      // Allows audio capture when selected
        });

        // Chrome requires video:true for the dialog to show audio option
        // We simply won't use the video track.

        chunks = [];
        mediaRecorder = new MediaRecorder(stream, {
            mimeType: "video/webm"   // ✔ Chrome default — always works
        });

        mediaRecorder.ondataavailable = e => {
            if (e.data.size > 0) chunks.push(e.data);
        };

        mediaRecorder.start();

        document.getElementById("start").disabled = true;
        document.getElementById("stop").disabled = false;
        document.getElementById("status").textContent = "Recording...";

    } catch (err) {
        console.error("Error starting recording:", err);
        alert("ERROR: Chrome blocked recording.\nSelect 'This Tab' and enable 'Share Audio'.");
    }
};

document.getElementById("stop").onclick = async () => {
    try {
        if (mediaRecorder) mediaRecorder.stop();
        if (stream) stream.getTracks().forEach(t => t.stop());

        document.getElementById("status").textContent = "Processing...";

        mediaRecorder.onstop = async () => {
            const blob = new Blob(chunks, { type: "video/webm" });

            let fd = new FormData();
            fd.append("file", blob, "meeting.webm");
            fd.append("email", document.getElementById("email").value.trim());

            const res = await fetch("http://127.0.0.1:5000/upload", {
                method: "POST",
                body: fd
            });

            const data = await res.json();
            console.log("Backend response:", data);

            document.getElementById("status").textContent = "Summary ready! Check console.";
            chunks = [];
        };

    } catch (err) {
        console.error("Error stopping:", err);
        alert("Failed to stop recording.");
    }
};
