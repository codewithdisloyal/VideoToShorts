<div align="center">
  
# 🎬 VideoToShorts AI

**AI-powered YouTube to Shorts converter using FastAPI, Groq Whisper, OpenCV, Librosa, and MoviePy.**

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Groq](https://img.shields.io/badge/Groq-AI-f55036?style=for-the-badge)](https://groq.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)

</div>

---

## 🚀 Overview

**VideoToShorts** is an advanced artificial intelligence tool built to seamlessly convert long-form YouTube videos into highly engaging, fast-paced Shorts. By leveraging state-of-the-art libraries for transcription, face tracking, and dynamic video editing, it automatically extracts the most compelling moments and renders them into optimized vertical formats.

### ✨ Key Features

- **🧠 AI Transcription**: Ultra-fast and accurate speech-to-text using **Groq Whisper**.
- **🎯 Dynamic Tracking**: Intelligent subject framing and face detection powered by **OpenCV**.
- **🎶 Audio Analysis**: Silence removal and audio enhancement using **Librosa**.
- **✂️ Auto-Editing**: Seamless rendering of short-form content with **MoviePy**.
- **⚡ High-Performance API**: Fully asynchronous backend engineered with **FastAPI**.

---

## 🛠️ Technology Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **Video Processing**: [MoviePy](https://zulko.github.io/moviepy/), [OpenCV](https://opencv.org/)
- **Audio Processing**: [Librosa](https://librosa.org/)
- **AI & ML**: Groq API (Whisper)

---

## ⚙️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/codewithdisloyal/VideoToShorts.git
   cd VideoToShorts
   ```

2. **Create a virtual environment & install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

4. **Run the Application:**
   ```bash
   python main.py
   ```
   The server will start at `http://localhost:8000`.

---

## 🤝 Supported By

This project is proudly supported by **[ZLVox](https://zlvox.com)** — Discover the best in tech, software development, and AI solutions. Visit [zlvox.com](https://zlvox.com) to learn more.

---

## 📝 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for more information.

<div align="center">
  <i>Developed with ❤️ by <a href="https://github.com/codewithdisloyal">codewithdisloyal</a></i>
</div>
