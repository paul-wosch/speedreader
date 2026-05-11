# speedreader

![Python](https://img.shields.io/badge/python-3.x-blue.svg)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/license-GPLv3-green.svg)
![Status](https://img.shields.io/badge/status-active-success)
![Tkinter](https://img.shields.io/badge/gui-Tkinter-orange)
![RSVP](https://img.shields.io/badge/reading-RSVP-red)

_A modern rewrite and expansion of the original speedreader project by trakBan: [https://github.com/trakBan/speedreader](https://github.com/trakBan/speedreader)._

📖 This project is a terminal and Tkinter-based rapid serial visual presentation (RSVP) reader designed for fast, distraction-free reading with adaptive pacing, improved ergonomics, web scraping support, enhanced configurability, and a significantly reworked architecture.

---

## ✨ Features

### ⚡ Core Reading Features

* Rapid Serial Visual Presentation (RSVP) reading mode
* Adaptive word delay calculation based on word complexity and length
* Dynamic punctuation and sentence stop delays
* Recalculated effective speed compensation
* Configurable words-per-line (WPL)
* Configurable characters-per-line (CPL)
* Countdown timer before playback starts
* Seek forward/backward while reading
* Pause and resume support

### 🖥️ GUI Improvements

* Experimental Tkinter GUI mode
* Adjustable font size
* Configurable window positioning
* Visual Optimal Recognition Point (ORP) alignment
* Real-time reading statistics and status updates
* Keyboard shortcut controls

### 🌐 Input Sources

* Local text files
* Website/article scraping via URL

### 📊 Observability & Debugging

* Configurable logging levels
* Delay plot data generation for adaptive timing analysis (CSV export)

### 🕸️ Optional Web Scraping Support

When installed, the following optional dependencies enable article extraction from websites:

* `requests`
* `beautifulsoup4`

---

## 📦 Installation

### 📥 Clone the Repository

```bash
git clone https://github.com/paul-wosch/speedreader.git
cd speedreader
````

### 🧩 Install optional Dependencies for Web Scraping Support

```bash
pip install requests beautifulsoup4
```

### 🔗 Create symbolic link for optional system wide usage (macOS)

```bash
chmod +x speedreader.py
ln -s /Path/to/speedreader/speedreader.py /Users/<username>/bin/speadreader
```

---

## 🚀 Usage

| Description                         | Command                                                |
| ----------------------------------- | ------------------------------------------------------ |
| Basic Usage                         | `python speedreader.py mybook.txt`                     |
| Set Reading Speed                   | `python speedreader.py mybook.txt 500`                 |
|                                     | `python speedreader.py -f mybook.txt -s 500`           |
| GUI Mode                            | `python speedreader.py -f mybook.txt -g`               |
| Read From a Website                 | `python speedreader.py -u https://example.com/article` |
| Enable Adaptive Timing              | `python speedreader.py -a`                             |
| Recalculate Effective Reading Speed | `python speedreader.py -r`                             |
| Generate Delay Plot CSV             | `python speedreader.py -g --plot`                      |

---

## 🛠️ Command Line Options

| Option                | Description                                |
| --------------------- | ------------------------------------------ |
| `-f`, `--file`        | Load text from a file                      |
| `-u`, `--url`         | Load and scrape text from a website        |
| `-s`, `--speed`       | Reading speed in WPM                       |
| `-w`, `--wpl`         | Maximum words per line                     |
| `-c`, `--cpl`         | Maximum characters per line                |
| `-t`, `--timer`       | Countdown timer before start               |
| `-g`, `--gui`         | Enable Tkinter GUI                         |
| `-z`, `--size`        | GUI font size                              |
| `-p`, `--position`    | GUI window position                        |
| `-a`, `--adaptive`    | Enable adaptive timing model               |
| `-r`, `--recalculate` | Compensate for effective speed differences |
| `-l`, `--loglevel`    | Set logging level                          |
| `--plot`              | Export adaptive delay data to CSV          |
| `-d`, `--debug`       | Print parsed argument debug info           |

---

## ⌨️ Keyboard Shortcuts (GUI)

| Key             | Action                    |
| --------------- | ------------------------- |
| `Space`         | Pause / Resume            |
| `+`             | Increase speed            |
| `-`             | Decrease speed            |
| `Shift + +`     | Increase speed by 100 WPM |
| `Shift + -`     | Decrease speed by 100 WPM |
| `Left Arrow`    | Seek backward             |
| `Right Arrow`   | Seek forward              |
| `Shift + Left`  | Seek backward further     |
| `Shift + Right` | Seek forward further      |

---

## 🧠 Adaptive Timing System

Unlike traditional RSVP readers that use fixed timing thresholds, this rewrite introduces a dynamic delay model that adjusts timing according to:

* Word length
* Punctuation
* Sentence boundaries
* Reading flow characteristics

This creates a smoother and more natural reading rhythm while preserving high reading speeds. The implementation is inspired by research into RSVP systems and readability optimization.

---

## 🎯 Project Goals

This rewrite focuses on:

* Cleaner architecture
* Improved configurability
* Better readability ergonomics
* More maintainable code structure
* Enhanced extensibility
* Improved logging and observability
* Better user interaction and control

---

## 🛣️ Roadmap

Potential future improvements:

* EPUB support
* PDF ingestion
* Better article extraction
* Session persistence
* Reading progress saving
* Themes and color customization
* Mouse controls
* Fullscreen reading mode
* Packaging for PyPI
* Cross-platform binary releases

---

## 📚 Research Inspiration

This project references research on RSVP reading systems, including:

* [Rapid Serial Visual Presentation in reading: The case of Spritz](https://www.researchgate.net/publication/279084843_Rapid_Serial_Visual_Presentation_in_reading_The_case_of_Spritz)
  Simone Benedetto et al., Computers in Human Behavior Volume 45, April 2015, Pages 352-358
  DOI: [https://doi.org/10.1016/j.chb.2014.12.043](https://doi.org/10.1016/j.chb.2014.12.043)

* [Large-scale evidence for logarithmic effects of word predictability on reading time](https://pmc.ncbi.nlm.nih.gov/articles/PMC10927576/)
  Cory Shain et al., Proceedings of the National Academy of Sciences of the United States of America, 2024 Feb 29, 121(10)
  DOI: [https://doi.org/10.1073/pnas.2307876121](https://doi.org/10.1073/pnas.2307876121)

* [Language Models Explain Word Reading Times Better Than Empirical Predictability](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2021.730570/full)
  Markus J. Hofmann et al., Frontiers in Artificial Intelligence, 02 February 2022
  DOI: [https://doi.org/10.3389/frai.2021.730570](https://doi.org/10.3389/frai.2021.730570)

---

## 📄 License

This project is licensed under the GNU General Public License v3.0.

See the [LICENSE](LICENCSE) file for details.

---

## 🙏 Acknowledgements

Original project inspiration:

* trakBan — original speedreader implementation: [https://github.com/trakBan/speedreader](https://github.com/trakBan/speedreader).

This repository is a comprehensive rewrite and expansion of the original concept with substantial architectural and feature enhancements.
