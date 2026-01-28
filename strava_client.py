"""Strava API Client Module"""
import os
import requests
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv


class StravaClient:
    """Client for interacting with the Strava API"""
    
    BASE_URL = "https://www.strava.com/api/v3"
    
    def __init__(self):
        """Initialize the Strava client with credentials from environment variables"""
        load_dotenv()
        self.client_id = os.getenv("STRAVA_CLIENT_ID")
        self.client_secret = os.getenv("STRAVA_CLIENT_SECRET")
        self.access_token = os.getenv("STRAVA_ACCESS_TOKEN")
        self.refresh_token = os.getenv("STRAVA_REFRESH_TOKEN")
        
        if not all([self.client_id, self.client_secret, self.access_token]):
            raise ValueError(
                "Missing Strava API credentials. "
                "Please set STRAVA_CLIENT_ID, STRAVA_CLIENT_SECRET, and STRAVA_ACCESS_TOKEN in .env file"
            )
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for API requests"""
        return {
            "Authorization": f"Bearer {self.access_token}"
        }
    
    def refresh_access_token(self) -> bool:
        """Refresh the access token if it has expired"""
        if not self.refresh_token:
            print("No refresh token available")
            return False
        
        try:
            print(f"Attempting to refresh access token...")
            response = requests.post(
                "https://www.strava.com/oauth/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": self.refresh_token,
                    "grant_type": "refresh_token"
                }
            )
            
            print(f"Token refresh response status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"Token refresh failed: {response.text}")
                return False
            
            response.raise_for_status()
            
            data = response.json()
            self.access_token = data["access_token"]
            self.refresh_token = data["refresh_token"]
            
            print("Access token refreshed successfully")
            
            # Update .env file
            self._update_env_file(data["access_token"], data["refresh_token"])
            return True
        except Exception as e:
            print(f"Error refreshing token: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _update_env_file(self, access_token: str, refresh_token: str):
        """Update the .env file with new tokens"""
        env_path = ".env"
        if not os.path.exists(env_path):
            return
        
        with open(env_path, "r") as f:
            lines = f.readlines()
        
        with open(env_path, "w") as f:
            for line in lines:
                if line.startswith("STRAVA_ACCESS_TOKEN="):
                    f.write(f"STRAVA_ACCESS_TOKEN={access_token}\n")
                elif line.startswith("STRAVA_REFRESH_TOKEN="):
                    f.write(f"STRAVA_REFRESH_TOKEN={refresh_token}\n")
                else:
                    f.write(line)
    
    def get_athlete(self) -> Optional[Dict]:
        """Get the authenticated athlete's information"""
        try:
            response = requests.get(
                f"{self.BASE_URL}/athlete",
                headers=self._get_headers()
            )
            
            if response.status_code == 401:
                # Try to refresh token
                if self.refresh_access_token():
                    return self.get_athlete()
                return None
            
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching athlete: {e}")
            return None
    
    def get_activity_detail(self, activity_id: int, _retry: bool = True) -> Optional[Dict]:
        """
        Get detailed information for a specific activity including photos
        
        Args:
            activity_id: The ID of the activity to fetch
            _retry: Internal flag to prevent infinite recursion
            
        Returns:
            Detailed activity dictionary or None
        """
        try:
            response = requests.get(
                f"{self.BASE_URL}/activities/{activity_id}",
                headers=self._get_headers()
            )
            
            if response.status_code == 401 and _retry:
                if self.refresh_access_token():
                    return self.get_activity_detail(activity_id, _retry=False)
                return None
            
            if response.status_code != 200:
                print(f"Error fetching activity {activity_id}: {response.status_code}")
                return None
            
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching activity detail: {e}")
            return None
    
    def get_activities(self, count: int = 10, _retry: bool = True) -> List[Dict]:
        """
        Get the last N activities for the authenticated athlete
        
        Args:
            count: Number of activities to fetch (default 10)
            _retry: Internal flag to prevent infinite recursion
            
        Returns:
            List of activity dictionaries
        """
        try:
            print(f"Fetching activities from Strava API...")
            response = requests.get(
                f"{self.BASE_URL}/athlete/activities",
                headers=self._get_headers(),
                params={"per_page": count}
            )
            
            print(f"Response status code: {response.status_code}")
            
            if response.status_code == 401 and _retry:
                print("Access token expired, attempting to refresh...")
                # Try to refresh token
                if self.refresh_access_token():
                    return self.get_activities(count, _retry=False)
                print("Failed to refresh token")
                return []
            
            if response.status_code != 200:
                print(f"API Error: {response.text}")
                return []
            
            response.raise_for_status()
            activities = response.json()
            print(f"Retrieved {len(activities)} activities")
            
            # Process activities to extract relevant information
            processed_activities = []
            for activity in activities:
                # If activity has photos, fetch detailed info to get photo URLs
                if activity.get("total_photo_count", 0) > 0:
                    print(f"Fetching details for activity '{activity.get('name')}' with photos...")
                    detailed_activity = self.get_activity_detail(activity["id"])
                    if detailed_activity:
                        activity = detailed_activity
                
                processed_activities.append(self._process_activity(activity))
            
            return processed_activities
        except Exception as e:
            print(f"Error fetching activities: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _process_activity(self, activity: Dict) -> Dict:
        """Process raw activity data to extract relevant fields"""
        # Convert meters to kilometers
        distance_km = activity.get("distance", 0) / 1000
        
        # Convert seconds to readable duration
        moving_time = activity.get("moving_time", 0)
        hours = moving_time // 3600
        minutes = (moving_time % 3600) // 60
        seconds = moving_time % 60
        
        if hours > 0:
            duration_str = f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            duration_str = f"{minutes}m {seconds}s"
        else:
            duration_str = f"{seconds}s"
        
        # Calculate pace (min/km) for running/walking activities
        pace_str = ""
        if distance_km > 0 and activity.get("type") in ["Run", "Walk"]:
            pace_seconds = moving_time / distance_km
            pace_min = int(pace_seconds // 60)
            pace_sec = int(pace_seconds % 60)
            pace_str = f"{pace_min}:{pace_sec:02d} min/km"
        
        # Calculate speed (km/h)
        speed_kmh = (distance_km / (moving_time / 3600)) if moving_time > 0 else 0
        
        # Parse date
        start_date = activity.get("start_date_local", "")
        try:
            date_obj = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            formatted_date = date_obj.strftime("%B %d, %Y at %I:%M %p")
        except:
            formatted_date = start_date
        
        # Log photo count for debugging
        photo_count = activity.get("total_photo_count", 0)
        activity_name = activity.get("name", "Unnamed Activity")
        print(f"Activity '{activity_name}' has {photo_count} photo(s)")
        if photo_count > 0:
            photos_data = activity.get("photos", {})
            print(f"  Photos data structure: {photos_data}")
        
        return {
            "name": activity.get("name", "Unnamed Activity"),
            "type": activity.get("type", "Unknown"),
            "distance_km": round(distance_km, 2),
            "duration": duration_str,
            "moving_time_seconds": moving_time,
            "elevation_gain": activity.get("total_elevation_gain", 0),
            "average_speed_kmh": round(speed_kmh, 2),
            "max_speed_kmh": round(activity.get("max_speed", 0) * 3.6, 2),
            "average_heartrate": activity.get("average_heartrate"),
            "max_heartrate": activity.get("max_heartrate"),
            "pace": pace_str,
            "start_date": formatted_date,
            "calories": activity.get("calories"),
            "achievement_count": activity.get("achievement_count", 0),
            "kudos_count": activity.get("kudos_count", 0),
            "comment_count": activity.get("comment_count", 0),
            "photos": activity.get("photos", {}),
            "total_photo_count": activity.get("total_photo_count", 0),
        }
