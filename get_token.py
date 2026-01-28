"""
Helper script to obtain Strava API access tokens with the correct permissions.
Run this script to get new access and refresh tokens with activity:read_all scope.
"""
import os
import webbrowser
from dotenv import load_dotenv
import requests

def get_authorization_url():
    """Generate and open the authorization URL"""
    load_dotenv()
    client_id = os.getenv("STRAVA_CLIENT_ID")
    
    if not client_id:
        print("ERROR: STRAVA_CLIENT_ID not found in .env file")
        return None
    
    # Authorization URL with activity:read_all scope
    auth_url = (
        f"https://www.strava.com/oauth/authorize"
        f"?client_id={client_id}"
        f"&response_type=code"
        f"&redirect_uri=http://localhost"
        f"&approval_prompt=force"
        f"&scope=read,activity:read_all"
    )
    
    print("=" * 70)
    print("STRAVA API TOKEN SETUP")
    print("=" * 70)
    print("\nStep 1: Opening authorization URL in your browser...")
    print(f"\nURL: {auth_url}")
    print("\nStep 2: Authorize the application in your browser")
    print("Step 3: You'll be redirected to a localhost URL that won't load")
    print("Step 4: Copy the ENTIRE URL from your browser's address bar")
    print("        (It will look like: http://localhost/?state=&code=XXXXXX&scope=...)")
    print("\n" + "=" * 70)
    
    webbrowser.open(auth_url)
    return True


def exchange_code_for_token(code):
    """Exchange authorization code for access and refresh tokens"""
    load_dotenv()
    client_id = os.getenv("STRAVA_CLIENT_ID")
    client_secret = os.getenv("STRAVA_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        print("ERROR: Missing STRAVA_CLIENT_ID or STRAVA_CLIENT_SECRET in .env file")
        return None
    
    try:
        response = requests.post(
            "https://www.strava.com/oauth/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "grant_type": "authorization_code"
            }
        )
        
        if response.status_code != 200:
            print(f"\nERROR: Token exchange failed")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
            return None
        
        data = response.json()
        return data
    
    except Exception as e:
        print(f"\nERROR: Exception during token exchange: {e}")
        return None


def update_env_file(access_token, refresh_token):
    """Update the .env file with new tokens"""
    try:
        with open(".env", "r") as f:
            lines = f.readlines()
        
        with open(".env", "w") as f:
            for line in lines:
                if line.startswith("STRAVA_ACCESS_TOKEN="):
                    f.write(f"STRAVA_ACCESS_TOKEN={access_token}\n")
                elif line.startswith("STRAVA_REFRESH_TOKEN="):
                    f.write(f"STRAVA_REFRESH_TOKEN={refresh_token}\n")
                else:
                    f.write(line)
        
        print("\n✅ .env file updated successfully!")
        return True
    
    except Exception as e:
        print(f"\nERROR: Failed to update .env file: {e}")
        return False


def main():
    """Main function"""
    if not get_authorization_url():
        return
    
    print("\nPaste the full redirect URL here:")
    redirect_url = input("> ").strip()
    
    # Extract the code from the URL
    if "code=" not in redirect_url:
        print("\nERROR: No authorization code found in the URL")
        print("Make sure you copied the entire URL from your browser")
        return
    
    try:
        code = redirect_url.split("code=")[1].split("&")[0]
        print(f"\n✓ Extracted authorization code: {code[:20]}...")
    except Exception as e:
        print(f"\nERROR: Failed to extract code from URL: {e}")
        return
    
    print("\nExchanging authorization code for tokens...")
    token_data = exchange_code_for_token(code)
    
    if not token_data:
        return
    
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")
    athlete_name = token_data.get("athlete", {}).get("firstname", "")
    
    if not access_token or not refresh_token:
        print("\nERROR: No tokens received from Strava")
        return
    
    print("\n" + "=" * 70)
    print("✅ SUCCESS! Tokens received")
    print("=" * 70)
    print(f"\nAthlete: {athlete_name}")
    print(f"Access Token: {access_token[:20]}...")
    print(f"Refresh Token: {refresh_token[:20]}...")
    
    if update_env_file(access_token, refresh_token):
        print("\n✅ Setup complete! You can now run: python app.py")
    else:
        print("\n⚠ Please manually update your .env file with these tokens:")
        print(f"\nSTRAVA_ACCESS_TOKEN={access_token}")
        print(f"STRAVA_REFRESH_TOKEN={refresh_token}")


if __name__ == "__main__":
    main()
