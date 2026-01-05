from tkinter import filedialog, messagebox
import customtkinter as ctk
import subprocess
import threading
import os
import cv2
import yt_dlp
import time
import glob

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class DatasetBuilderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Frame Catcher Tool")
        self.geometry("1050x750")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self.lbl_title = ctk.CTkLabel(self, text="Youtube Frame Extractor", font=("Roboto", 24))
        self.lbl_title.grid(row=0, column=0, pady=10)

        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.input_frame.grid_columnconfigure(1, weight=1)

        self.lbl_url_input = ctk.CTkLabel(self.input_frame, text="Insert URL:")
        self.lbl_url_input.grid(row=0, column=0, padx=10, pady=10)
        self.entry_url = ctk.CTkEntry(self.input_frame, placeholder_text="Please, insert a youtube VIDEO url")
        self.entry_url.grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        self.lbl_interval = ctk.CTkLabel(self.input_frame, text="Skip Interval (seconds):")
        self.lbl_interval.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.entry_interval = ctk.CTkEntry(self.input_frame, placeholder_text="e.g., 5: This will save one frame every 5 seconds")
        self.entry_interval.grid(row=1, column=1, padx=10, pady=10, sticky="w")

        self.target_folder = os.path.join(os.getcwd(), "dataset_raw")
        self.btn_folder = ctk.CTkButton(self.input_frame, text="Select Target Folder", command=self.select_folder)
        self.btn_folder.grid(row=3, column=0, padx=10, pady=10, sticky="w")

        self.lbl_folder_path = ctk.CTkLabel(self.input_frame, text=f"Target Folder: {self.target_folder}")
        self.lbl_folder_path.grid(row=3, column=1, padx=10, pady=10, sticky="w")

        self.lbl_counter = ctk.CTkLabel(self.input_frame, text="Files in Target Folder: 0")
        self.lbl_counter.grid(row=4, column=0, padx=10, pady=10, sticky="w")

        self.quality_option = ctk.CTkOptionMenu(
            self.input_frame,
            values=["Max", "1080p", "720p", "480p", "360p", "144p"],
            command=self.set_quality,
            width=150)
        
        self.quality_option.set("720p")
        self.quality_option.grid(row=2, column=1, padx=10, pady=10, sticky="ns")
            
        self.btn_start = ctk.CTkButton(self, text="Start Extraction", command=self.start_thread, height=40, font=("Roboto", 14, "bold"))
        self.btn_start.grid(row=2, column=0, pady=20, sticky="ew", padx=20)

        self.textbox = ctk.CTkTextbox(self, width=600, corner_radius=10)
        self.textbox.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")
        self.log("Sys ready. Waiting for input...")

    def select_folder(self):
        folder_selected = ""
        try:
            cmd = ["zenity", "--file-selection", "--directory", "--title=Select Target Folder"]
            folder_selected = subprocess.check_output(cmd).decode("utf-8").strip()
        except subprocess.CalledProcessError:
            pass
        except:
            self.log("Zenity not available, using default dialog.")
            folder_selected = filedialog.askdirectory(title="Select Target Folder")

        if folder_selected:
            self.target_folder = folder_selected
            display_name = "..." + folder_selected[-30:] if len(folder_selected) > 30 else folder_selected
            self.lbl_folder_path.configure(text=display_name)
            self.update_file_count()

    def update_file_count(self):
        try:
            count = len(glob.glob(os.path.join(self.target_folder, "*.jpg")))
            self.lbl_counter.configure(text=f"Files in Target Folder: {count}")
        except Exception as e:
            self.log(f"Error updating file count: {e}")

    def set_quality(self, choice):
        self.selected_quality = choice
        
    def log(self, message):
        self.textbox.insert("end", message + "\n")
        self.textbox.see("end")

    def start_thread(self):
        url=self.entry_url.get()
        interval=self.entry_interval.get()
        quality=self.selected_quality

        if not url:
            self.log("Please, insert an URL.")
            return
        if not interval.isdigit() or int(interval) <= 0:
            self.log("Please, insert a valid skip interval (positive integer).")
            return
        
        self.btn_start.configure(state="disabled", text="Processing...")

        thread = threading.Thread(target=self.run, args=(url, int(interval), quality))
        thread.start()

    def run(self, url, interval, quality):
        try:
            folder = self.target_folder
            if not os.path.exists(folder):
                self.log("Making /dataset_raw folder...")
                os.makedirs(folder)
            self.log(f"Initiating at '{url}'")

            for f in glob.glob("temp_video.*"):
                self.log(f"Removing old temp file {f}...")
                os.remove(f)
                self.log('Old temp file removed.')
            
            if quality == "Max":
                format_str = 'bestvideo[vcodec^=avc1]/bestvideo[vcodec^=mp4v]/bestvideo[vcodec=h264]/bestvideo'
            else:
                height = quality.replace("p", "")
                format_str = f'bestvideo[height<={height}][vcodec^=avc1]/bestvideo[height<={height}][vcodec^=mp4v]/bestvideo[height<={height}][vcodec=h264]/bestvideo[height<={height}]'
            
            ydl_opts = {
                'format': format_str,
                'outtmpl': 'temp_video.%(ext)s',
                'quiet': True,
                'no_warnings': True,
                'postprocessors': [{
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4',
                }],
                'postprocessor_args': [
                    '-c:v', 'libx264',
                    '-an',
                    '-preset', 'fast',
                    '-pix_fmt', 'yuv420p'
                ]
            }

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    self.log("Downloading video (forcing H.264 codec for compatibility)...")
                    info = ydl.extract_info(url, download=False)
                    formats = info.get('formats', [])
                    
                    h264_found = False
                    for f in formats:
                        vcodec = f.get('vcodec', '')
                        if 'avc' in vcodec.lower() or 'h264' in vcodec.lower() or 'mp4' in vcodec.lower():
                            h264_found = True
                            break
                    
                    if not h264_found:
                        self.log("WARNING: No H.264 format found. Download may fail with OpenCV.")
                        self.log("Attempting download anyway...")
                    
                    ydl.download([url])
                self.log("Video downloaded successfully.")
            except Exception as e:
                self.log(f"Error downloading video: {e}")
                self.btn_start.configure(state="normal", text="Start Extraction")
                return
            
            files = glob.glob("temp_video.*")
            if not files:
                self.log("No video file found after download.")
                self.log("Check if target folder exists and you have write permissions.")
                self.btn_start.configure(state="normal", text="Start Extraction")
                return
            
            video_path = files[0]
            self.log(f"Processing video file: {video_path}")
            
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                self.log("ERROR: OpenCV cannot open the video file.")
                self.log("This likely means the video codec is not supported (possibly AV1).")
                self.log("Attempting FFmpeg conversion workaround...")
                
                converted_path = "temp_video_converted.mp4"
                try:
                    subprocess.run([
                        'ffmpeg', '-i', video_path,
                        '-c:v', 'libx264',
                        '-preset', 'fast',
                        '-pix_fmt', 'yuv420p',
                        '-an',
                        '-y',
                        converted_path
                    ], check=True, capture_output=True)
                    
                    self.log("Conversion successful. Retrying with converted file...")
                    video_path = converted_path
                    cap = cv2.VideoCapture(video_path)
                    
                    if not cap.isOpened():
                        self.log("ERROR: Still cannot open video after conversion.")
                        self.log("Your FFmpeg may not support this video format.")
                        self.btn_start.configure(state="normal", text="Start Extraction")
                        return
                except subprocess.CalledProcessError as e:
                    self.log(f"FFmpeg conversion failed: {e}")
                    self.log("Install FFmpeg with: sudo apt install ffmpeg")
                    self.btn_start.configure(state="normal", text="Start Extraction")
                    return
            
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            frame_interval = int(fps * interval)
            if frame_interval <= 0: frame_interval = 1

            frame_count = 0
            saved_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret: 
                    break

                if frame_count % frame_interval == 0:
                    fname = os.path.join(folder, f"frame_{frame_count}.jpg")
                    cv2.imwrite(fname, frame)
                    saved_count += 1
                    if saved_count % 10 == 0:
                        self.log(f"Saved {saved_count} frames...")
                frame_count += 1

            cap.release()
            
            for temp_file in glob.glob("temp_video*"):
                try: 
                    os.remove(temp_file)
                    self.log(f"Removed temp file: {temp_file}")
                except Exception as e:
                    self.log(f"Could not remove temp file {temp_file}: {e}")
            
            if frame_count == 0:
                self.log("!!!!!!!!!!!!!!!!!!!")
                self.log("No frames were extracted.")
                self.log("Possible causes:")
                self.log("1. Video codec not supported by OpenCV (AV1 likely)")
                self.log("2. FFmpeg not installed or incomplete")
                self.log("3. Try: sudo apt update && sudo apt install ffmpeg")
                self.log("!!!!!!!!!!!!!!!!!!!")
            else:
                self.log(f"Extraction completed. Total frames saved: {saved_count}")
            
            self.update_file_count()
            self.btn_start.configure(state="normal", text="Start Extraction")

        except Exception as e:
            self.log(f"Error during extraction: {e}")
            self.btn_start.configure(state="normal", text="Start Extraction")
            return

if __name__ == "__main__":
    app = DatasetBuilderApp()
    app.mainloop()