module.exports = {
  apps: [
    {
      name: "mesh-30d-bus",
      script: "mesh_telemetry_sync.py",
      cwd: "/data/data/com.termux/files/home/live-command-center",
      interpreter: "python3",
      autorestart: true,
      max_memory_restart: "96M",
      out_file: "/dev/null",
      error_file: "/dev/null"
    },
    {
      name: "hud-host-8098",
      script: "hud_static_host.py",
      cwd: "/data/data/com.termux/files/home/live-command-center",
      interpreter: "python3",
      autorestart: true,
      max_memory_restart: "64M",
      out_file: "/dev/null",
      error_file: "/dev/null"
    },
    {
      name: "trinity-core",
      script: "trinity_core.py",
      cwd: "/data/data/com.termux/files/home/live-command-center",
      interpreter: "python3",
      autorestart: true,
      max_memory_restart: "160M",
      out_file: "/dev/null",
      error_file: "/dev/null"
    }
  ]
};
