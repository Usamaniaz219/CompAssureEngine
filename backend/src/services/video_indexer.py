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
        self.vi_name = os.getenv("AZURE_VI_NAME","brand")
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

    def get_account_token(self,arm_token):
        '''
        Exchanges the ARM token for a Video Indexer account team

        '''
        url = (
            f"https://management.azure.com/subscriptions/{self.subscription_id}"
            f"/resourceGroups/{self.resource_group}"
            f"/providers/Microsoft.VideoIndexer/accounts/{self.vi_name}"
            f"/generateAccessToken?api-version=2024-01-01"
        )
        
        headers = {
            "Authorization": f"Bearer {arm_token}"
        }

        payload = {"permissions": "Contributor","Scope": "Account"}
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            raise Exception(f"Failed to get account token: {response.status_code} - {response.text}")
        return response.json().get("accessToken")
    
    # Function to download YouTube video using yt-dlp
    def download_youtube_video(self, video_url, output_path="temp_video.mp4"):
        '''Downloads a youtube video into a local file'''
        logger.info(f"Starting download of YouTube video: {video_url}")
        ydl_opts = {
            "format": 'best[ext=mp4]',
            "outtmpl": output_path, # output template
            "quiet": False,
            # "overwrites": True  
            "no_warnings" : False,
            "extractor_args" : {'youtube':{'player_client':['andriod','web']}},
            'http_headers' : {
                'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([video_url])
            logger.info(f"Video downloaded successfully: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to download video: {str(e)}")
            raise 

    # Upload video to Azure Video Indexer
    def upload_video(self,video_path,video_name):
        arm_tokem = self.get_access_token()
        vi_token = self.get_account_token(arm_tokem)
        api_url = f"https://api.videoindexer.ai/{self.location}/Accounts/{self.account_id}/Videos"

        params = {
            "accessToken":vi_token,
            "name": video_name,
            "privacy": "Private",
            "indexingPreset": "Default"
        }

        logger.info(f"Uploading video to Azure Video Indexer: {video_name}")

        # open the file in binary and stream it on azure
        with open(video_path, "rb") as video_file:
            files = {'file': video_file}
            response = requests.post(api_url,params=params,files=files)
        
        if response.status_code !=200:
            raise Exception(f"Failed to upload video: {response.status_code} - {response.text}")
        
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






    
    
        
         

