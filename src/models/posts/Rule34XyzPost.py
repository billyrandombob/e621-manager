from src.models.posts.Post import Post


class Rule34XyzPost(Post):
    def __init__(self, file_path, metadata):
        super().__init__(file_path)

        self.category = 'rule34xyz'
        self.source = '{0}%0Ahttps://rule34.xyz/post/{1}'.format(self.source, metadata['id'])
        self.rating="u"
        
        if 'tags' in metadata:
            self.tags = metadata['tags']
        if 'extension' in metadata:
            self.tags.append(metadata['extension'])
        if 'format' in metadata:
            self.tags.append(metadata['format'])
        self.prepend_prefix('r34z')
        self.tags.append('{0}_(source)'.format(self.category))
        self.clean_tags()