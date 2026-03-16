<!DOCTYPE html>
<html>
<head>
  <title>Keyboard Diagnostic Recorder</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      text-align: center;
      margin: 40px;
    }
    #log {
      width: 90%;
      height: 200px;
      margin-top: 20px;
      font-family: monospace;
    }
    button {
      margin: 10px;
      padding: 10px 20px;
      font-size: 16px;
    }
    #status {
      font-weight: bold;
      margin-top: 10px;
    }
  </style>
</head>
<body>

  <h2>Keyboard Diagnostic Tool</h2>

  <button onclick="startRecording()">Start Recording</button>
  <button onclick="stopRecording()">Stop Recording</button>
  <button onclick="downloadLog()">Download Log</button>

  <div id="status">Status: Not Recording</div>

  <textarea id="log" readonly placeholder="Key log will appear here..."></textarea>

  <script>
    let recording = false;
    let logData = [];

    function startRecording() {
      recording = true;
      document.getElementById("status").innerText = "Status: Recording...";
    }

    function stopRecording() {
      recording = false;
      document.getElementById("status").innerText = "Status: Stopped";
    }

    document.addEventListener("keydown", (event) => {
      if (!recording) return;

      const timestamp = new Date().toLocaleTimeString();
      const entry = `${timestamp} | Key: ${event.key} | Code: ${event.code}`;
      
      logData.push(entry);
      document.getElementById("log").value = logData.join("\n");
    });

    function downloadLog() {
      const blob = new Blob([logData.join("\n")], { type: "text/plain" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "keyboard-diagnostic-log.txt";
      link.click();
    }
  </script>

</body>
</html>