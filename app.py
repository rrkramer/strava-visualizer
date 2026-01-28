"""Strava Activities Carousel - Main Application"""
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from typing import List, Dict, Optional
from strava_client import StravaClient
from PIL import Image, ImageTk
import io
import requests


class ActivityCarousel:
    """GUI application that displays Strava activities in a rotating carousel"""
    
    def __init__(self, root):
        """Initialize the carousel application"""
        self.root = root
        self.root.title("Strava Activities Carousel")
        self.root.geometry("1400x800")
        self.root.resizable(False, False)  # Fixed size window
        self.root.configure(bg="#1a2332")  # Dark blue-gray background
        
        self.activities = []
        self.current_index = 0
        self.is_running = False
        self.rotation_thread = None
        self.current_image = None  # Keep reference to prevent garbage collection
        self.card_images = {}  # Store all card images to prevent garbage collection
        self.default_images = {}  # Store default images
        
        # Initialize Strava client
        try:
            self.strava_client = StravaClient()
        except ValueError as e:
            messagebox.showerror("Configuration Error", str(e))
            self.root.quit()
            return
        
        self.setup_ui()
        self.load_activities()
    
    def setup_ui(self):
        """Set up the user interface"""
        # Main container
        self.main_frame = tk.Frame(self.root, bg="#1a2332")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Top bar
        top_bar = tk.Frame(self.main_frame, bg="#0d1117", height=80)
        top_bar.pack(fill=tk.X, side=tk.TOP)
        top_bar.pack_propagate(False)
        
        # Title in top bar
        title_label = tk.Label(
            top_bar,
            text="Latest Strava Activities",
            font=("Arial", 28, "bold"),
            bg="#0d1117",
            fg="#FFFFFF"
        )
        title_label.pack(side=tk.LEFT, padx=40, pady=20)
        
        # Carousel container
        carousel_container = tk.Frame(self.main_frame, bg="#1a2332")
        carousel_container.pack(fill=tk.BOTH, expand=True, pady=40, padx=40)
        
        # Cards frame - will hold 3 visible cards
        self.cards_frame = tk.Frame(carousel_container, bg="#1a2332")
        self.cards_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create 3 card containers with different sizes
        self.card_widgets = []
        for i in range(3):
            if i == 1:  # Middle card - full size
                card = self.create_card_widget(self.cards_frame, scale=1.0)
                card.pack(side=tk.LEFT, padx=15, fill=tk.BOTH, expand=True)
            else:  # Side cards - smaller
                card = self.create_card_widget(self.cards_frame, scale=0.75)
                card.pack(side=tk.LEFT, padx=15, pady=50, fill=tk.BOTH, expand=True)
            self.card_widgets.append(card)
        
        # Create stat labels (will be populated dynamically)
        self.stat_labels = {}
        
        # Navigation arrows (overlay on sides)
        self.prev_button = tk.Button(
            self.cards_frame,
            text="‹",
            command=self.scroll_left,
            font=("Arial", 40, "bold"),
            bg="#2d3748",
            fg="#FFFFFF",
            width=2,
            cursor="hand2",
            border=0,
            activebackground="#4a5568",
            activeforeground="#FFFFFF"
        )
        self.prev_button.place(relx=0, rely=0.5, anchor="w")
        
        self.next_button = tk.Button(
            self.cards_frame,
            text="›",
            command=self.scroll_right,
            font=("Arial", 40, "bold"),
            bg="#2d3748",
            fg="#FFFFFF",
            width=2,
            cursor="hand2",
            border=0,
            activebackground="#4a5568",
            activeforeground="#FFFFFF"
        )
        self.next_button.place(relx=1, rely=0.5, anchor="e")
        
        # Pagination dots
        self.dots_frame = tk.Frame(self.main_frame, bg="#1a2332")
        self.dots_frame.pack(pady=10)
        self.dots = []
        for i in range(5):
            dot = tk.Label(
                self.dots_frame,
                text="●",
                font=("Arial", 12),
                bg="#1a2332",
                fg="#4a5568"
            )
            dot.pack(side=tk.LEFT, padx=4)
            self.dots.append(dot)
        
        # Control buttons at bottom
        control_frame = tk.Frame(self.main_frame, bg="#1a2332")
        control_frame.pack(pady=10)
        
        self.play_pause_button = tk.Button(
            control_frame,
            text="⏸ Pause",
            command=self.toggle_autoplay,
            font=("Arial", 11, "bold"),
            bg="#ff6b35",
            fg="#FFFFFF",
            padx=25,
            pady=8,
            cursor="hand2",
            border=0,
            activebackground="#e85d2a",
            activeforeground="#FFFFFF"
        )
        self.play_pause_button.pack(side=tk.LEFT, padx=10)
        
        # Status label
        self.status_label = tk.Label(
            control_frame,
            text="Loading activities...",
            font=("Arial", 10),
            bg="#1a2332",
            fg="#FFFFFF"
        )
        self.status_label.pack(side=tk.LEFT, padx=10)
    
    def load_activities(self):
        """Load activities from Strava API"""
        self.status_label.config(text="Fetching activities from Strava...")
        self.root.update()
        
        # Fetch activities in a separate thread to avoid freezing UI
        def fetch():
            self.activities = self.strava_client.get_activities(count=10)
            
            if not self.activities:
                self.root.after(0, lambda: messagebox.showerror(
                    "Error",
                    "Could not fetch activities. Please check your API credentials and internet connection."
                ))
                self.status_label.config(text="Failed to load activities")
                return
            
            self.root.after(0, self.on_activities_loaded)
        
        threading.Thread(target=fetch, daemon=True).start()
    
    def create_default_image(self, activity_type: str, width: int = 400, height: int = 500) -> ImageTk.PhotoImage:
        """Create a default image for activity type"""
        from PIL import ImageDraw, ImageFont
        
        # Create a gradient background
        img = Image.new('RGB', (width, height), '#2d3748')
        draw = ImageDraw.Draw(img)
        
        # Create gradient effect
        for i in range(height):
            ratio = i / height
            r = int(45 + (26 - 45) * ratio)
            g = int(55 + (35 - 55) * ratio)
            b = int(72 + (56 - 72) * ratio)
            color = f'#{r:02x}{g:02x}{b:02x}'
            draw.line([(0, i), (width, i)], fill=color)
        
        # Draw icon based on activity type
        icon_size = 120
        center_x = width // 2
        center_y = height // 2
        
        if activity_type.lower() in ['run', 'walk', 'hike']:
            # Draw running shoe icon
            emoji_text = '👟'
        elif activity_type.lower() in ['ride', 'cycling', 'bike', 'virtualride']:
            # Draw bike icon
            emoji_text = '🚴'
        elif activity_type.lower() in ['swim']:
            emoji_text = '🏊'
        else:
            emoji_text = '💪'
        
        # Draw large emoji
        try:
            font = ImageFont.truetype("seguiemj.ttf", icon_size)
            draw.text((center_x, center_y), emoji_text, font=font, fill='white', anchor='mm')
        except:
            # Fallback if emoji font not available
            font = ImageFont.truetype("arial.ttf", 48)
            draw.text((center_x, center_y), activity_type.upper(), font=font, fill='white', anchor='mm')
        
        return ImageTk.PhotoImage(img)
    
    def create_card_widget(self, parent, scale=1.0):
        """Create a single card widget container with optional scaling"""
        card_frame = tk.Frame(parent, bg="#2d3748", relief=tk.RAISED, borderwidth=0)
        card_frame.scale = scale  # Store scale for later use
        
        # Store references to card elements
        card_frame.image_label = tk.Label(card_frame, bg="#2d3748")
        card_frame.image_label.pack(fill=tk.BOTH, expand=True)
        
        # Overlay frame for text (positioned on top of image)
        overlay = tk.Frame(card_frame.image_label, bg="#2d3748")
        
        # Top section - athlete info
        card_frame.athlete_frame = tk.Frame(overlay, bg="#2d3748")
        card_frame.athlete_label = tk.Label(
            card_frame.athlete_frame,
            text="",
            font=("Arial", 11),
            bg="#2d3748",
            fg="#FFFFFF",
            anchor="w"
        )
        card_frame.athlete_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        card_frame.time_label = tk.Label(
            card_frame.athlete_frame,
            text="",
            font=("Arial", 9),
            bg="#2d3748",
            fg="#CCCCCC"
        )
        card_frame.time_label.pack(side=tk.LEFT)
        
        # Title
        card_frame.title_label = tk.Label(
            overlay,
            text="",
            font=("Arial", 20, "bold"),
            bg="#2d3748",
            fg="#FFFFFF",
            wraplength=350,
            anchor="w",
            justify=tk.LEFT
        )
        
        # Stats frame at bottom
        card_frame.stats_frame = tk.Frame(overlay, bg="#1a2332")
        
        return card_frame
    
    def on_activities_loaded(self):
        """Callback when activities are successfully loaded"""
        if not self.activities:
            self.status_label.config(text="No activities found. Check console for errors.")
            print("\
=== No activities were retrieved ===")
            print("Please check:")
            print("1. Your API credentials in the .env file")
            print("2. That your access token has the 'activity:read_all' scope")
            print("3. That you have activities on your Strava account")
            print("4. Your internet connection")
            return
        
        self.status_label.config(text="")
        self.current_index = 0
        self.update_carousel_display()
        self.start_autoplay()
    
    def update_carousel_display(self):
        """Update the display to show 3 cards starting from current_index"""
        for i, card in enumerate(self.card_widgets):
            activity_index = (self.current_index + i) % len(self.activities)
            activity = self.activities[activity_index]
            self.populate_card(card, activity)
        
        # Update pagination dots
        for i, dot in enumerate(self.dots):
            if i == self.current_index:
                dot.config(fg="#ff6b35")
            else:
                dot.config(fg="#4a5568")
    
    def populate_card(self, card, activity):
        """Populate a card widget with activity data"""
        # Load activity image (always returns an image now)
        photo_img = self.load_activity_image(activity)
        
        # Store reference to prevent garbage collection
        card_key = id(card)
        self.card_images[card_key] = photo_img
        
        card.image_label.config(image=photo_img)
        card.image_label.image = photo_img  # Keep reference
        
        # Clear previous overlay content
        for widget in card.image_label.winfo_children():
            widget.destroy()
        
        # Create semi-transparent overlay (don't cover entire image)
        # Top section for athlete info with semi-transparent background
        top_section = tk.Frame(card.image_label, bg="#1a1a1a", height=50)
        top_section.place(relx=0, rely=0, relwidth=1)
        top_section.pack_propagate(False)
        
        athlete_label = tk.Label(
            top_section,
            text=f"Athlete  •  {self.format_relative_time(activity['start_date'])}",
            font=("Arial", 10),
            bg="#1a1a1a",
            fg="#FFFFFF"
        )
        athlete_label.pack(side=tk.LEFT, padx=15, pady=10)
        
        # Title at top with semi-transparent background (below athlete info)
        title_frame = tk.Frame(card.image_label, bg="#1a1a1a")
        title_frame.place(relx=0, y=50, relwidth=1)
        
        title_label = tk.Label(
            title_frame,
            text=activity['name'],
            font=("Arial", 20, "bold"),
            bg="#1a1a1a",
            fg="#FFFFFF",
            wraplength=350,
            padx=20,
            pady=10
        )
        title_label.pack()
        
        # Stats at bottom with semi-transparent background
        stats_bg = tk.Frame(card.image_label, bg="#0d0d0d", height=100)
        stats_bg.place(relx=0, rely=1, relwidth=1, anchor="sw")
        stats_bg.pack_propagate(False)
        
        stats_container = tk.Frame(stats_bg, bg="#0d0d0d")
        stats_container.pack(expand=True)
        
        # Create compact stat items
        stat_frame = tk.Frame(stats_container, bg="#0d0d0d")
        stat_frame.pack()
        
        # Distance
        self.create_compact_stat(stat_frame, "📍", f"{activity['distance_km']} km", "Distance", 0)
        
        # Duration
        self.create_compact_stat(stat_frame, "⏱", activity['duration'], "Duration", 1)
        
        # Elevation
        self.create_compact_stat(stat_frame, "⛰", f"{activity['elevation_gain']} m", "Elevation", 2)
        
        # Speed or Pace
        if activity['pace']:
            self.create_compact_stat(stat_frame, "🏃", activity['pace'], "Pace", 3)
        else:
            self.create_compact_stat(stat_frame, "⚡", f"{activity['average_speed_kmh']} km/h", "Speed", 3)
    
    def create_compact_stat(self, parent, icon, value, label, col):
        """Create a compact stat display"""
        stat_container = tk.Frame(parent, bg="#0d0d0d")
        stat_container.grid(row=0, column=col, padx=15, pady=10)
        
        icon_label = tk.Label(
            stat_container,
            text=icon,
            font=("Arial", 16),
            bg="#0d0d0d",
            fg="#FFFFFF"
        )
        icon_label.pack()
        
        value_label = tk.Label(
            stat_container,
            text=value,
            font=("Arial", 14, "bold"),
            bg="#0d0d0d",
            fg="#FFFFFF"
        )
        value_label.pack()
        
        label_widget = tk.Label(
            stat_container,
            text=label,
            font=("Arial", 9),
            bg="#0d0d0d",
            fg="#CCCCCC"
        )
        label_widget.pack()
    
    def format_relative_time(self, date_str):
        """Format date as relative time (Yesterday, 2 days ago, etc.)"""
        try:
            # Simple format for now
            return date_str.split(" at ")[0] if " at " in date_str else date_str
        except:
            return date_str
    
    def load_activity_image(self, activity: Dict) -> ImageTk.PhotoImage:
        """Load and resize activity image if available, otherwise return default"""
        activity_type = activity.get('type', 'Activity')
        
        # Check if activity has photos
        photos = activity.get('photos', {})
        if photos and isinstance(photos, dict) and photos.get('count', 0) > 0:
            try:
                # Get the first photo's URL
                photo_url = photos.get('primary', {}).get('urls', {}).get('600')
                if photo_url:
                    print(f"Loading photo for activity '{activity.get('name')}': {photo_url}")
                    # Download the image
                    response = requests.get(photo_url, timeout=5)
                    response.raise_for_status()
                    
                    # Load image
                    img_data = Image.open(io.BytesIO(response.content))
                    
                    # Resize to card dimensions while maintaining aspect ratio
                    target_width = 400
                    target_height = 500
                    
                    # Calculate aspect ratios
                    img_aspect = img_data.width / img_data.height
                    target_aspect = target_width / target_height
                    
                    if img_aspect > target_aspect:
                        # Image is wider - fit to width
                        new_width = target_width
                        new_height = int(target_width / img_aspect)
                    else:
                        # Image is taller - fit to height
                        new_height = target_height
                        new_width = int(target_height * img_aspect)
                    
                    # Resize image maintaining aspect ratio
                    img_data = img_data.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    # Create black background and paste resized image centered
                    final_img = Image.new('RGB', (target_width, target_height), (0, 0, 0))
                    offset_x = (target_width - new_width) // 2
                    offset_y = (target_height - new_height) // 2
                    final_img.paste(img_data, (offset_x, offset_y))
                    
                    # Convert to PhotoImage
                    return ImageTk.PhotoImage(final_img)
                else:
                    print(f"Activity '{activity.get('name')}' has photos but no URL found. Photo structure: {photos}")
            except Exception as e:
                print(f"Error loading activity image: {e}")
        
        # Return default image if no photo or error
        print(f"Using default image for activity type: {activity_type}")
        if activity_type not in self.default_images:
            self.default_images[activity_type] = self.create_default_image(activity_type)
        
        return self.default_images[activity_type]
    
    def create_stat_row(self, parent, icon, label, value, row, col=0):
        """Create a row displaying a statistic"""
        container = tk.Frame(parent, bg="#1A1A1A")
        container.grid(row=row, column=col, sticky="ew", pady=8, padx=10)
        
        icon_label = tk.Label(
            container,
            text=icon,
            font=("Arial", 18),
            bg="#1A1A1A",
            fg="#FF0000"
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 15))
        
        text_frame = tk.Frame(container, bg="#1A1A1A")
        text_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        label_widget = tk.Label(
            text_frame,
            text=label,
            font=("Arial", 11),
            bg="#1A1A1A",
            fg="#FFFFFF",
            anchor="w"
        )
        label_widget.pack(anchor="w")
        
        value_widget = tk.Label(
            text_frame,
            text=value,
            font=("Arial", 16, "bold"),
            bg="#1A1A1A",
            fg="#FF0000",
            anchor="w"
        )
        value_widget.pack(anchor="w")
        
        return value_widget
    
    def display_activity(self, index):
        """Display an activity at the given index"""
        if not self.activities or index >= len(self.activities):
            return
        
        self.current_index = index
        activity = self.activities[index]
        
        # Load and display activity image if available
        self.current_image = self.load_activity_image(activity)
        if self.current_image:
            self.image_label.config(image=self.current_image)
            self.image_label.pack(pady=(10, 5))
        else:
            self.image_label.pack_forget()
        
        # Update title and subtitle
        self.activity_title.config(text=activity["name"])
        self.activity_subtitle.config(
            text=f"{activity['type']} • {activity['start_date']}"
        )
        
        # Clear previous stats
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        
        # Configure grid for two columns
        self.stats_frame.columnconfigure(0, weight=1)
        self.stats_frame.columnconfigure(1, weight=1)
        
        # Display statistics in two columns
        # Left column stats
        row = 0
        
        # Distance (Left)
        self.create_stat_row(
            self.stats_frame,
            "📏",
            "Distance",
            f"{activity['distance_km']} km",
            row, col=0
        )
        
        # Duration (Right)
        self.create_stat_row(
            self.stats_frame,
            "⏱",
            "Duration",
            activity['duration'],
            row, col=1
        )
        row += 1
        
        # Speed (Left)
        self.create_stat_row(
            self.stats_frame,
            "⚡",
            "Average Speed",
            f"{activity['average_speed_kmh']} km/h",
            row, col=0
        )
        
        # Elevation (Right)
        self.create_stat_row(
            self.stats_frame,
            "⛰",
            "Elevation Gain",
            f"{activity['elevation_gain']} m",
            row, col=1
        )
        row += 1
        
        # Pace (if available) (Left)
        pace_added = False
        if activity['pace']:
            self.create_stat_row(
                self.stats_frame,
                "🏃",
                "Average Pace",
                activity['pace'],
                row, col=0
            )
            pace_added = True
        
        # Heart rate (if available) (Right or Left if no pace)
        if activity['average_heartrate']:
            col = 1 if pace_added else 0
            self.create_stat_row(
                self.stats_frame,
                "❤",
                "Average Heart Rate",
                f"{int(activity['average_heartrate'])} bpm",
                row, col=col
            )
        
        if pace_added or activity['average_heartrate']:
            row += 1
        
        # Social stats spanning both columns
        social_text = f"👍 {activity['kudos_count']}  💬 {activity['comment_count']}  🏆 {activity['achievement_count']}"
        social_label = tk.Label(
            self.stats_frame,
            text=social_text,
            font=("Arial", 14, "bold"),
            bg="#1A1A1A",
            fg="#FFFFFF"
        )
        social_label.grid(row=row, column=0, columnspan=2, pady=(20, 0))
        
    
    def scroll_left(self):
        """Scroll carousel to the left with animation"""
        if self.activities:
            self.current_index = (self.current_index - 1) % len(self.activities)
            self.animate_transition()
    
    def scroll_right(self):
        """Scroll carousel to the right with animation"""
        if self.activities:
            self.current_index = (self.current_index + 1) % len(self.activities)
            self.animate_transition()
    
    def animate_transition(self):
        """Animate the transition between cards"""
        # Disable buttons during animation
        self.prev_button.config(state=tk.DISABLED)
        self.next_button.config(state=tk.DISABLED)
        
        # Update display
        self.update_carousel_display()
        
        # Re-enable buttons after a short delay
        self.root.after(150, lambda: self.prev_button.config(state=tk.NORMAL))
        self.root.after(150, lambda: self.next_button.config(state=tk.NORMAL))
    
    def show_next(self):
        """Show the next activity"""
        self.scroll_right()
    
    def show_previous(self):
        """Show the previous activity"""
        self.scroll_left()
    
    def start_autoplay(self):
        """Start automatic rotation of activities"""
        self.is_running = True
        self.play_pause_button.config(text="⏸ Pause")
        
        if self.rotation_thread is None or not self.rotation_thread.is_alive():
            self.rotation_thread = threading.Thread(target=self._rotation_loop, daemon=True)
            self.rotation_thread.start()
    
    def stop_autoplay(self):
        """Stop automatic rotation"""
        self.is_running = False
        self.play_pause_button.config(text="▶ Play")
    
    def toggle_autoplay(self):
        """Toggle autoplay on/off"""
        if self.is_running:
            self.stop_autoplay()
        else:
            self.start_autoplay()
    
    def _rotation_loop(self):
        """Loop that rotates activities every 5 seconds"""
        while True:
            if not self.is_running:
                time.sleep(0.1)
                continue
            
            time.sleep(5)  # Wait 5 seconds
            
            if self.is_running and self.activities:
                # Update UI from main thread
                self.root.after(0, self.show_next)
    
    def run(self):
        """Start the application"""
        self.root.mainloop()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = ActivityCarousel(root)
    app.run()


if __name__ == "__main__":
    main()

