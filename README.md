# Strava Activities Carousel

A Python desktop application that displays your last 5 Strava activities in an auto-rotating carousel. Each activity is shown for 5 seconds with detailed statistics including distance, duration, pace, elevation, heart rate, and social engagement metrics.

## Features

- 🎠 **Auto-rotating carousel** - Activities automatically rotate every 5 seconds
- 📊 **Detailed statistics** - Distance, duration, pace, speed, elevation gain, heart rate
- 🎨 **Beautiful UI** - Clean interface with Strava's signature orange branding
- ⏯️ **Manual controls** - Play/pause, next, and previous buttons
- 🔄 **Token refresh** - Automatically refreshes expired access tokens
- 💪 **Activity types** - Supports all Strava activity types (Run, Ride, Swim, etc.)

## Screenshots

The application displays:
- Activity name and type
- Date and time of activity
- Distance (km)
- Duration
- Average pace (for runs/walks)
- Average speed
- Elevation gain
- Heart rate (if available)
- Kudos, comments, and achievements

## Prerequisites

- Python 3.8 or higher
- A Strava account
- Strava API credentials (Client ID, Client Secret, Access Token)

## Getting Strava API Credentials

1. Go to https://www.strava.com/settings/api
2. Create an application (if you haven't already)
3. Note down your **Client ID** and **Client Secret**
4. To get your **Access Token** and **Refresh Token**:
   - Use the authorization URL: `https://www.strava.com/oauth/authorize?client_id=YOUR_CLIENT_ID&response_type=code&redirect_uri=http://localhost&approval_prompt=force&scope=activity:read_all`
   - Replace `YOUR_CLIENT_ID` with your actual client ID
   - Authorize the application
   - You'll be redirected to a URL like `http://localhost/?state=&code=AUTHORIZATION_CODE&scope=read,activity:read_all`
   - Copy the `code` from the URL
   - Exchange it for tokens using:
     ```bash
     curl -X POST https://www.strava.com/oauth/token \
       -d client_id=YOUR_CLIENT_ID \
       -d client_secret=YOUR_CLIENT_SECRET \
       -d code=AUTHORIZATION_CODE \
       -d grant_type=authorization_code
     ```
   - The response will contain your `access_token` and `refresh_token`

## Installation

1. **Clone or download this repository**

2. **Install required packages**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your API credentials**:
   - Open the `.env` file
   - Fill in your Strava API credentials:
     ```
     STRAVA_CLIENT_ID=your_client_id
     STRAVA_CLIENT_SECRET=your_client_secret
     STRAVA_ACCESS_TOKEN=your_access_token
     STRAVA_REFRESH_TOKEN=your_refresh_token
     ```

## Usage

Run the application:

```bash
python app.py
```

### Controls

- **Play/Pause Button**: Toggle automatic rotation on/off
- **Next Button**: Manually advance to the next activity
- **Previous Button**: Go back to the previous activity

The carousel will automatically rotate through your activities every 5 seconds when playing.

## Project Structure

```
strava-visualizer/
├── app.py                 # Main GUI application
├── strava_client.py       # Strava API client module
├── requirements.txt       # Python dependencies
├── .env                   # API credentials (you need to fill this)
├── .env.example          # Example configuration file
├── .gitignore            # Git ignore rules
└── README.md             # This file
```

## Dependencies

- **stravalib**: Strava API wrapper
- **requests**: HTTP library for API calls
- **python-dotenv**: Load environment variables from .env file
- **tkinter**: GUI framework (included with Python)
- **pillow**: Image processing library

## Troubleshooting

### "Missing Strava API credentials" error
- Make sure you've created the `.env` file and filled in all required credentials
- Check that there are no extra spaces or quotes around your credentials

### "Could not fetch activities" error
- Verify your access token is valid
- Check your internet connection
- Make sure your API application has the `activity:read_all` scope
- The application will attempt to refresh your token automatically if it's expired

### No activities showing
- Ensure you have at least one activity on your Strava account
- Check that your access token has the correct permissions

## Making it a Standalone Executable

To create a standalone .exe file (Windows):

1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```

2. Create the executable:
   ```bash
   pyinstaller --onefile --windowed --name "Strava Carousel" app.py
   ```

3. The executable will be in the `dist` folder
4. **Important**: Copy the `.env` file to the same directory as the executable

## Security Notes

- Keep your `.env` file secure and never commit it to version control
- The `.gitignore` file is configured to exclude `.env` automatically
- Your access tokens grant access to your Strava data, so protect them carefully

## License

This project is open source and available for personal use.

## Contributing

Feel free to submit issues, fork the repository, and create pull requests for any improvements.

## Author

Created with ❤️ for Strava enthusiasts
