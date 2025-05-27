const fileInput = document.getElementById("fileInput");
const startBtn = document.getElementById("startListening");
const status = document.getElementById("status");
const viewer = document.getElementById("viewer");

let zoomLevel = 1;
let rotation = 0;
let darkMode = false;

const recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
recognition.lang = 'en-US';
recognition.interimResults = false;
recognition.continuous = true;

recognition.onresult = (event) => {
  const command = event.results[event.results.length - 1][0].transcript.toLowerCase();
  console.log("Heard:", command);
  status.textContent = `Heard: "${command}"`;

  if (command.includes("scroll down")) {
    window.scrollBy(0, 150);
  } else if (command.includes("scroll up")) {
    window.scrollBy(0, -150);
  } else if (command.includes("zoom in")) {
    zoomLevel += 0.1;
    viewer.style.zoom = zoomLevel;
  } else if (command.includes("zoom out")) {
    zoomLevel = Math.max(0.1, zoomLevel - 0.1);
    viewer.style.zoom = zoomLevel;
  } else if (command.includes("reset zoom")) {
    zoomLevel = 1;
    viewer.style.zoom = zoomLevel;
  } else if (command.includes("rotate")) {
    rotation = (rotation + 90) % 360;
    viewer.style.transform = `rotate(${rotation}deg)`;
  } else if (command.includes("fit to screen")) {
    viewer.style.width = "100%";
    viewer.style.height = "100%";
    viewer.style.objectFit = "contain";
  } else if (command.includes("dark mode")) {
    document.body.style.backgroundColor = "#121212";
    document.body.style.color = "#fff";
    darkMode = true;
  } else if (command.includes("light mode")) {
    document.body.style.backgroundColor = "#fff";
    document.body.style.color = "#000";
    darkMode = false;
  } else if (command.includes("open file")) {
    fileInput.click();
  } else if (command.includes("exit")) {
    window.close();
  } else {
    status.textContent = `Unrecognized command: "${command}"`;
  }
};

recognition.onerror = (e) => {
  console.error("Speech error:", e.error);
  status.textContent = "❌ " + e.error;
};

startBtn.onclick = () => {
  recognition.start();
  status.textContent = "🎧 Listening...";
};

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (file) {
    const url = URL.createObjectURL(file);
    viewer.src = url;

    // Set correct type for embed (PDF or image)
    if (file.type === "application/pdf") {
      viewer.type = "application/pdf";
    } else {
      viewer.type = file.type;
    }

    zoomLevel = 1;
    rotation = 0;
    viewer.style.zoom = 1;
    viewer.style.transform = "rotate(0deg)";
  }
});
