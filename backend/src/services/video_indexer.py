'''
Connector : Python code and Azure Video Indexer API

'''
import os
import time
import logging
import requests
import yt_dlp
from azure.identity import DefaultAzureCredential

logger = logging.getLogger("video-indexer")

class VideoIndexerService:
    def __init__(self):
        self.account_id = os.getenv("AZURE_VI_ACCOUNT_ID")
        self.location  = os.getenv("AZURE_VI_LOCATION")
        self.subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
        self.resource_group = os.getenv("AZURE_RESOURCE_GROUP")
        self.vi_name = os.getenv("AZURE_VI_NAME")
        self.credential = DefaultAzureCredential()

    def get_access_token(self):
        '''
        Generates an ARM Access Token 
        '''
        try:
            token_object = self.credential.get_token("https://management.azure.com/.default")
            return token_object.token
        except Exception as e:
            logger.error(f"Failed to obtain access token: {str(e)}")
            raise



    def get_account_token(self, arm_token, retries=5):
        url = (
            f"https://management.azure.com/subscriptions/{self.subscription_id}"
            f"/resourceGroups/{self.resource_group}"
            f"/providers/Microsoft.VideoIndexer/accounts/{self.vi_name}"
            f"/generateAccessToken?api-version=2022-08-01"
        )

        headers = {
            "Authorization": f"Bearer {arm_token}",
            "Content-Type": "application/json"
        }

        payload = {
            "permissionType": "Contributor",
            "scope": "Account"
        }

        for attempt in range(retries):
            response = requests.post(url, headers=headers, json=payload)

            if response.status_code == 200:
                return response.json().get("accessToken")

            elif response.status_code in [500, 502, 503]:
                wait_time = 2 ** attempt
                logger.warning(f"Retry {attempt+1}: Azure 5xx error. Waiting {wait_time}s")
                time.sleep(wait_time)

            else:
                raise Exception(
                    f"Failed to get account token: {response.status_code} - {response.text}"
                )

            raise Exception("Exceeded retries for account token")

    
    def download_youtube_video(self, url, output_path="temp_video_1.mp4"):
        """Downloads a YouTube video to a local file."""
        logger.info(f"Downloading YouTube video: {url}")
        
        ydl_opts = {
         'format': 'best',
         'outtmpl': output_path, # output template
         'quiet': False,
         'no_warnings': False,
    # Add these options:
         'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
         'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

}
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            logger.info("Download complete.")
            return output_path
        except Exception as e:
            raise Exception(f"YouTube Download Failed: {str(e)}")
        
        
      # --- UPDATED FUNCTION: Upload Local File ---
    def upload_video(self, video_path, video_name):
        """Uploads a LOCAL FILE to Azure Video Indexer."""
        arm_token = self.get_access_token()
        vi_token = self.get_account_token(arm_token)
        api_url = f"https://api.videoindexer.ai/{self.location}/Accounts/{self.account_id}/Videos"

        params = {
            "accessToken": vi_token,
            "name": "test-video",
            "privacy": "Private",
            # "indexingPreset": "Default"
}
        
        logger.info(f"Uploading file {video_path} to Azure...")
        
        # Open the file in binary mode and stream it to Azure
        with open(video_path, 'rb') as video_file:
            files = {'file': video_file}
            response = requests.post(api_url, params=params, files=files, timeout=120)
        
        if response.status_code != 200:
            raise Exception(f"Azure Upload Failed: {response.text}")
            
        return response.json().get("id")


        
    def wait_for_processing(self,video_id):
        logger.info(f"Waiting for the video  {video_id} to be processed by Azure Video Indexer...")
        while True:
            arm_tokem = self.get_access_token()
            vi_token = self.get_account_token(arm_tokem)
            url =  f"https://api.videoindexer.ai/{self.location}/Accounts/{self.account_id}/Videos"
            params = {"accessToken":vi_token}
            response = requests.get(url,params=params)
            data = response.json()
            state = data.get("state")
            if state == "Processed":
                return data
            elif state == "Failed":
                raise Exception(f"Video indexing failed for video ID: {video_id}")
            elif state == "Quarantined":
                raise Exception(f"Video is quarantined (Copyright/Content Policy Violation) and cannot be processed for video ID: {video_id}")
            logger.info(f"Status: {state}. Checking again in 30 seconds...")
            time.sleep(30)

            

    def extract_data(self,vi_json):
        '''
        Parses the Json data into our State format '''

        transcript_lines = []

        for v in vi_json.get("videos",[]):
            for insight in v.get("insights",{}).get("transcript",[]):
                transcript_lines.append(insight.get("text"))

        ocr_lines = []
        for v in vi_json.get("videos",[]):
            for insight in v.get("insights",{}).get("ocr",[]):
                ocr_lines.append(insight.get("text"))

        return {
            "transcript": "\n".join(transcript_lines),
            "ocr_text": ocr_lines,
            "video_metadata": {
                "duration" : vi_json.get("summarizedInsights",{}).get("duration"),
                "platform" : "youtube"
            }

        }






    
    
        
         

