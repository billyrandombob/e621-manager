import json
from src.models.posts.TheHentaiWorldPost import TheHentaiWorldPost
from src.models.posts.TwitterPost import TwitterPost
from src.models.posts.RedditPost import RedditPost
from src.models.posts.GelbooruPost import GelbooruPost
from src.models.posts.FurbooruPost import FurbooruPost
from src.models.posts.DerpibooruPost import DerpibooruPost
from src.models.posts.Rule34UsPost import Rule34UsPost
from src.models.posts.Rule34WorldPost import Rule34WorldPost
from src.models.posts.Rule34XyzPost import Rule34XyzPost
from src.models.posts.Rule34XxxPost import Rule34XxxPost
from src.models.posts.PornhubPost import PornhubPost
from src.models.posts.PatreonPost import PatreonPost
from src.models.posts.YanderePost import YanderePost
from src.models.posts.KonachanPost import KonachanPost
from src.models.posts.E621Post import E621Post
from src.models.posts.PixivPost import PixivPost
from src.models.posts.SubscribestarPost import SubscribestarPost
from src.models.posts.SankakuPost import SankakuPost
from src.models.posts.DanbooruPost import DanbooruPost
from src.models.posts.AIBooruPost import AIBooruPost
from src.models.posts.SexComPost import SexComPost
from src.models.posts.Post import Post
from termcolor import colored


class PostFactory(object):
    
    def create_metadata_item(self, file_path):
        try:
            with open('{0}.json'.format(file_path), 'r') as meta_file:
                metadata = json.load(meta_file)
        except:
            print(colored('Error creating metadata file.',  'red'))
            print(colored('Creating generic item', 'magenta'))
            return Post(file_path)

        category = metadata['category']
        
        if category == 'aibooru':
            return AIBooruPost(file_path, metadata)
        if category == 'danbooru':
            return DanbooruPost(file_path, metadata)
        if category == 'derpibooru':
            return DerpibooruPost(file_path, metadata)
        if category == 'e621':
            return E621Post(file_path, metadata)
        if category == 'furbooru':
            return FurbooruPost(file_path, metadata)
        if category == 'gelbooru':
            return GelbooruPost(file_path, metadata)
        if category == 'konachan':
            return KonachanPost(file_path, metadata)
        if category == 'patreon':
            return PatreonPost(file_path, metadata)
        if category == 'pixiv':
            return PixivPost(file_path, metadata)
        if category == 'pornhub':
            return PornhubPost(file_path, metadata)
        if category == 'reddit':
            return RedditPost(file_path, metadata)
        if category == 'rule34':
            return Rule34XxxPost(file_path, metadata)
        if category == 'rule34us':
            return Rule34UsPost(file_path, metadata)
        if category == 'rule34world':
            return Rule34WorldPost(file_path, metadata)
        if category == 'rule34xyz':
            return Rule34XyzPost(file_path, metadata)
        if category == 'sankaku':
            return SankakuPost(file_path, metadata)
        if category == 'sexcom':
            return SexComPost(file_path, metadata)
        if category == 'subscribestar':
            return SubscribestarPost(file_path, metadata)
        if category == 'thehentaiworld':
            return TheHentaiWorldPost(file_path, metadata)
        if category == 'twitter':
            return TwitterPost(file_path, metadata)
        if category == 'yandere':
            return YanderePost(file_path, metadata)
        
        print('No metadata parser found for {0}. Using generic metadata.'.format(category))
        return Post(file_path)
    
    def create(self, file_path, use_metadata, rating, tags, source):
        post = None
        if use_metadata:
            post = self.create_metadata_item(file_path)
        else:
            post = Post(file_path, source_string=source)
            
        if rating:
            post.rating = rating
        
        if tags:
            post.tags.extend(tags.split())
            
        # if source:
        #     post.source = source
        
        return post
        