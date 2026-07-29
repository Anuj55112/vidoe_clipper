import math
from pathlib import Path
from typing import Dict, Any, List

class SubtitleGenerator:
    @staticmethod
    def format_time(seconds: float) -> str:
        """Formats seconds into ASS time format: H:MM:SS.cs"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centiseconds = int(round((seconds % 1) * 100))
        if centiseconds == 100:
            secs += 1
            centiseconds = 0
            if secs == 60:
                minutes += 1
                secs = 0
                if minutes == 60:
                    hours += 1
                    minutes = 0
        return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

    @classmethod
    def generate_ass(
        cls,
        words_list: List[Dict[str, Any]],
        output_path: Path,
        style_name: str = "Alex Hormozi",
        start_time_offset: float = 0.0,
        end_time_offset: float = 0.0
    ) -> Path:
        """
        Generates an ASS subtitle file from a list of words with word-level timestamps.
        Only includes words that fall between start_time_offset and end_time_offset.
        """
        # Filter and normalize word timestamps relative to clip start
        clip_words = []
        for w in words_list:
            w_start = w["start"]
            w_end = w["end"]
            if w_end > start_time_offset and w_start < end_time_offset + 0.5:
                # Normalize time
                clip_words.append({
                    "word": w["word"].strip().upper() if style_name in ["Alex Hormozi", "Mr Beast"] else w["word"].strip(),
                    "start": max(0.0, w_start - start_time_offset),
                    "end": max(0.0, w_end - start_time_offset)
                })

        # Group words into lines
        # Different styles have different words-per-line and grouping criteria
        max_words = 3
        max_duration = 1.5
        
        if style_name == "Alex Hormozi":
            max_words = 2
            max_duration = 1.0
        elif style_name == "Mr Beast":
            max_words = 3
            max_duration = 1.2
        elif style_name == "Minimal":
            max_words = 5
            max_duration = 2.5
        elif style_name == "Podcast":
            max_words = 4
            max_duration = 2.0

        lines = []
        current_line = []
        
        for w in clip_words:
            if not current_line:
                current_line.append(w)
            else:
                line_duration = w["end"] - current_line[0]["start"]
                if len(current_line) < max_words and line_duration <= max_duration:
                    current_line.append(w)
                else:
                    lines.append(current_line)
                    current_line = [w]
        if current_line:
            lines.append(current_line)

        # Style Definitions (ABGR color format: &H AABBGGRR)
        # Font options: Impact, Arial, Montserrat, Helvetica
        styles = {
            "Alex Hormozi": {
                "Fontname": "Impact",
                "Fontsize": "70",
                "PrimaryColour": "&H0000FFFF",  # Highlight: Yellow
                "SecondaryColour": "&H00FFFFFF",# Normal: White
                "OutlineColour": "&H00000000",  # Black border
                "BackColour": "&H00000000",     # Black shadow
                "Bold": "-1",
                "Outline": "4",
                "Shadow": "0",
                "Alignment": "5",               # Center middle
                "MarginV": "960"                # Vertically centered on 9:16 (1920/2)
            },
            "Mr Beast": {
                "Fontname": "Impact",
                "Fontsize": "80",
                "PrimaryColour": "&H0000FF00",  # Highlight: Green
                "SecondaryColour": "&H00FFFFFF",# Normal: White
                "OutlineColour": "&H00000000",  # Black border
                "BackColour": "&H80000000",     # Translucent shadow
                "Bold": "-1",
                "Outline": "5",
                "Shadow": "3",
                "Alignment": "5",
                "MarginV": "960"
            },
            "Minimal": {
                "Fontname": "Arial",
                "Fontsize": "45",
                "PrimaryColour": "&H00FFFFFF",  # No highlight (all white)
                "SecondaryColour": "&H00FFFFFF",
                "OutlineColour": "&H00000000",
                "BackColour": "&H00000000",
                "Bold": "0",
                "Outline": "2",
                "Shadow": "0",
                "Alignment": "2",               # Center bottom
                "MarginV": "150"                # Near bottom
            },
            "Podcast": {
                "Fontname": "Arial",
                "Fontsize": "50",
                "PrimaryColour": "&H0000FFFF",  # Yellow highlight
                "SecondaryColour": "&H00E0E0E0",# Light grey normal
                "OutlineColour": "&H00000000",
                "BackColour": "&H00000000",
                "Bold": "-1",
                "Outline": "2",
                "Shadow": "1",
                "Alignment": "2",
                "MarginV": "250"
            }
        }

        # Select style config
        style = styles.get(style_name, styles["Alex Hormozi"])

        # Write ASS File Content
        ass_content = f"""[Script Info]
Title: ScrollStop AI Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style['Fontname']},{style['Fontsize']},{style['PrimaryColour']},{style['SecondaryColour']},{style['OutlineColour']},{style['BackColour']},{style['Bold']},0,0,0,100,100,0,0,1,{style['Outline']},{style['Shadow']},{style['Alignment']},10,10,{style['MarginV']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        for line in lines:
            line_start = line[0]["start"]
            line_end = line[-1]["end"]
            
            line_start_str = cls.format_time(line_start)
            line_end_str = cls.format_time(line_end)
            
            # Construct text with karaoke tags
            text_parts = []
            prev_end = line_start
            
            for i, w in enumerate(line):
                # Calculate silent gap before this word (if any) in centiseconds
                gap = w["start"] - prev_end
                if gap > 0.01:
                    gap_cs = int(round(gap * 100))
                    text_parts.append(f"{{\\k{gap_cs}}}")
                
                # Calculate word duration in centiseconds
                w_duration = w["end"] - w["start"]
                # Ensure minimum 1 centisecond
                w_duration_cs = max(1, int(round(w_duration * 100)))
                
                # Append word and space
                # If this is Hormozi or Mr Beast, let's optionally add color tags or size tags dynamically,
                # but standard ASS karaoke \\k tags will automatically highlight them
                if style_name == "Minimal":
                    # Minimal doesn't use karaoke, just plain text
                    text_parts.append(f"{w['word']} ")
                else:
                    text_parts.append(f"{{\\k{w_duration_cs}}}{w['word']} ")
                    
                prev_end = w["end"]
                
            line_text = "".join(text_parts).strip()
            
            margin_v = style.get('MarginV', 20)
            ass_content += f"Dialogue: 0,{line_start_str},{line_end_str},Default,,0,0,{margin_v},,{line_text}\n"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(ass_content)
            
        return output_path
