from src.models.posts.Post import Post

class TwitterPost(Post):
    def __init__(self, file_path, metadata):
        super().__init__(file_path)
        
        self.category = 'twitter/x'
        self.source = 'https://x.com/{0}/status/{1}'.format(
            metadata['user']['name'], metadata['tweet_id'])
        

        self.description = metadata['content']
        self.rating = 'g'

        if metadata['sensitive']:
            self.rating = 'u'

        if 'hashtags' in metadata:
            self.tags = metadata['hashtags']
        else:
            self.tags = []
        self.tags.append(metadata['user']['name'])
        self.tags.append(metadata['author']['name'])
        self.tags.append(metadata['extension'])
        
        self.prepend_prefix('twx')
        self.tags.append('{0}_(source)'.format(self.category))
        self.tags.append("rating_request")
        self.clean_tags()