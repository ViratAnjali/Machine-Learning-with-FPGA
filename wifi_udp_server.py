#!/usr/bin/env python
# coding: utf-8
# udp_server_separate.py
# Receiver for phone UDP sensor stream. Writes separate CSVs for ACC and GYR and sends ACKs.
import socket, os, json, time
from datetime import datetime

# --- configure ---
BASE_DIR = r"C:\Users\anjal\Sensor_Data\sensor_logs"
HOST = "0.0.0.0"
PORT = 9999   # change if port already in use
# -----------------

os.makedirs(BASE_DIR, exist_ok=True)
date_str = datetime.utcnow().strftime("%Y-%m-%d")
folder = os.path.join(BASE_DIR, date_str)
os.makedirs(folder, exist_ok=True)

# create session-specific filenames (one for acc, one for gyr)
session_ts = datetime.utcnow().strftime("%H%M%S")
acc_path = os.path.join(folder, f"acc_{date_str}_{session_ts}.csv")
gyr_path = os.path.join(folder, f"gyr_{date_str}_{session_ts}.csv")

print("ACC logging to:", acc_path)
print("GYR logging to:", gyr_path)

# ensure headers
def ensure_header(path):
   if not os.path.exists(path):
       try:
           with open(path, "w", encoding="utf-8") as f:
               f.write("recv_iso,sensor,client_ts,x,y,z,samplingHz,seq,client_addr\n")
       except Exception as e:
           print("Failed to create header for", path, e)

ensure_header(acc_path)
ensure_header(gyr_path)

# bind UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
   sock.bind((HOST, PORT))
except OSError as e:
   print("Failed to bind UDP socket:", e)
   print("If the port is already in use, change PORT variable at top of file.")
   raise

print(f"Listening on {HOST}:{PORT}")

while True:
   try:
       data, addr = sock.recvfrom(65536)
       s = data.decode("utf-8", errors="replace").strip()
       # debug print raw
       # print("RAW from", addr, ":", s)
       try:
           j = json.loads(s)
       except Exception as e:
           print("bad json from", addr, ":", e)
           # optionally send a negative ack or ignore
           continue

       seq = j.get("seq", "")
       sensor = j.get("sensor", "").upper()
       x = j.get("x", "")
       y = j.get("y", "")
       z = j.get("z", "")
       samplingHz = j.get("samplingHz", "")
       client_ts = j.get("ts", "")

       line = f"{datetime.utcnow().isoformat()},{sensor},{client_ts},{x},{y},{z},{samplingHz},{seq},{addr[0]}:{addr[1]}\n"

       # choose file based on sensor type
       try:
           if sensor == "ACC":
               with open(acc_path, "a", encoding="utf-8") as f:
                   f.write(line)
                   f.flush()
               print("WROTE ACC:", line.strip())
           elif sensor == "GYR" or sensor == "GYROSCOPE":
               with open(gyr_path, "a", encoding="utf-8") as f:
                   f.write(line)
                   f.flush()
               print("WROTE GYR:", line.strip())
           else:
               # fallback: write to a misc file
               misc_path = os.path.join(folder, f"misc_{date_str}_{session_ts}.csv")
               with open(misc_path, "a", encoding="utf-8") as f:
                   f.write(line)
                   f.flush()
               print("WROTE MISC:", line.strip())
       except Exception as e:
           print("WRITE ERROR:", e)

       # send ACK back to sender (include seq so phone can match)
       try:
           ack_obj = {"ack": seq}
           ack_bytes = (json.dumps(ack_obj)).encode("utf-8")
           sock.sendto(ack_bytes, addr)
           print("Sent ACK for seq", seq, "to", addr)
       except Exception as e:
           print("ACK send failed:", e)

   except KeyboardInterrupt:
       print("Server stopping by user")
       break
   except Exception as e:
       print("Top-level recv error:", e)
       time.sleep(0.1)