import json
from os import path
import time
from typing import List
from urllib.parse import urljoin, urlparse
import hashlib

from termcolor import colored
from src.models.posts.SzurubooruPost import SzurubooruPost
from src.models.posts.Post import Post
import src.services.post_service as ps
import src.uploader.uploader as up

def print_menu():
    print('Please make a selection:')
    print(' 1 - Upload Posts')
    print(' 2 - Add Tags to Posts')
    print(' 3 - Remove Tags from Posts')
    print(' 4 - Delete Posts')
    print(' 5 - Add Posts to Favs')
    print(' 6 - Change Posts Ratings')
    print(' 7 - Add Posts to Pool')
    print(' 8 - Set Parent Post')
    print(' 9 - Transfer from Szurubooru')
    print('10 - Scrub from Szurubooru')
    print('11 - Delete from Szurubooru')
    print('12 - Scrub from e621')
    print('13 - Transfer from me621')
    print(' 0 - Return')

def confirm_yes(prompt: str) -> bool:
    selection = None
    while selection not in ['y', 'Y', 'n', 'N', '']:
        selection = input('{0} (Y/n): '.format(prompt)).lower().strip()

    if selection == 'y' or selection == 'Y' or selection == '':
        return True
    else:
        return False

def confirm_no(prompt: str) -> bool:
    selection = None
    while selection not in ['y', 'Y', 'n', 'N', '']:
        selection = input('{0} (y/N): '.format(prompt)).lower().strip()

    if selection == 'n' or selection == 'N' or selection == '':
        return True
    else:
        return False

def search_szurubooru_by_tags(config) -> tuple[List[SzurubooruPost], str]:
    tags: str = input('Enter tags to search (leave blank to return):\n')
    if tags.strip() == '':
            return None
    return ps.search_szuru_posts(config, tags), tags

def search_e621_by_tags(config) -> tuple[List, str]:
    tags: str = input('Enter tags to search (leave blank to return):\n')
    if tags.strip() == '':
            return None
    return ps.search_posts(config, tags), tags

def upload_posts(config):
    selection: str = ''
    while selection != 0:
        
        print('Upload Posts')
        print('1 - Upload directory')
        print('2 - Upload file')
        print('0 - Return')
        selection = input('Selection: ')
        
        if selection == '1':
            print(colored('uploading directory', 'magenta'))
            up.upload_directory(config)
            print()
        elif selection == '2':
            print(colored('uploading file', 'magenta'))
        elif selection == '0':
            return
        
def delete_posts_by_search(config):
    posts, _ = search_e621_by_tags(config)

    if posts == None or len(posts) == 0:
        return

    ps.delete_posts(config, posts)
        
def delete_posts(config):
    selection: str = ''
    while selection != '0':
        print('Delete posts')
        print('1 - By search ')
        print('2 - By IDs')
        print('3 - By ID range')
        print('0 - Return')
        selection = input('Selection: ')
        print()

        
        if selection == '1':
            delete_posts_by_search(config)
            return
        elif selection == '2':
            #TODO: Delete posts with ids
            print('Not Implemented\n')
            return
        elif selection == '3':
            #TODO: Delete posts posts within range
            print('Not Implemented\n')
            return

def scrub_szurubooru_duplicates(config):
    posts, tags = search_szurubooru_by_tags(config)
    
    if posts == None or len(posts) == 0:
        print('No posts found')
        return

    if confirm_no('Scrub posts?'):
        return

    count = 0
    for post in posts:
        md5: str = "md5:" + post.checksumMD5
        count = count + 1
        print('Post {0}/{1}:\nSearch: {2}'.format(count, len(posts), tags))
        e621posts = ps.search_posts(config, md5)
        print('md5: {0}\nSzurubooru ID: {1}'.format(post.checksumMD5, post.id))
        if len(e621posts) >= 1:
            print('e621 ID: {0}\nDuplicate: True'.format(e621posts[0]['id']))
            success = ps.delete_szurubooru_post(config, post)
            if success:
                print(colored('Successfully scrubbed post\n'.format(e621posts[0]['id']), 'green'))
            else:
                print(colored('Failed to scrub post\n'.format(e621posts[0]['id']), 'red'))
        else:
            print('Duplicate: False\n')

    return
        
def transfer_by_search(config):
    posts, _ = search_szurubooru_by_tags(config)
    
    if posts == None or len(posts) == 0:
        return
    
    keep_tags = True
    if confirm_no('Keep original tags?'):
        keep_tags = False
    print()
    
    to_add: str = input('Add tags:\n')
    print()

    to_add_list: List[str] = str.split(to_add.strip(), ' ')
    
    rating: str = input('Rating (Leave blank to keep original):')
    rating = rating.lower()
    
    count = 1
    max_retries = config['max_retries']
    total_posts = len(posts)
    for post in posts[::-1]:
        print('({0}/{1}) Transferring post {2}...'.format(count, total_posts, post.id))
        if keep_tags == False:
            post.tags = []
        
        if len(rating) > 0:
            post.safety = rating

        sources = post.source.split('\n')
        new_sources = []
        for source in sources:
            parsed = urlparse(post.source)
            if parsed.netloc == '':
                source = 'local:{0}'.format(source)
            new_sources.append(source)
        
        source_string = '%0A'.join(new_sources)
        file_path = path.join(config['szurubooru']['media_directory'], post.contentUrl.split('/')[-1])
        converted = post.convert('szru', file_path)
        converted.source = source_string
        
        new_tags = list()
        for tag in to_add_list:
            if len(tag) > 0:
                new_tags.append(tag.strip())
        
        converted.tags = converted.tags + new_tags
        
        wait_time = 1
        success = False
        retries = 0
        while success == False:
            try:
                response = ps.create_post(config, converted)
                resp_json = json.loads(response.text)
                
                if response.status_code == 200:
                    url = urljoin(config['hostname'], resp_json['location'])
                    print(colored('Success! {0}'.format(url), 'green'))
                    success = True
                    count = count + 1
                elif '"reason":"duplicate"' in response.text:
                    print(colored('Duplicate post ({0}). Skipping...'.format(resp_json['post_id']), 'yellow'))
                    success = True
                    count += 1
                else:
                    success = False
                    retries += 1
                    
                    if retries > max_retries:
                        success = True
                        print(colored(
                            'Failed to transfer after {0} retries.\n\t{1}\n\tSkipping...'
                            .format(max_retries, response.text), 
                            'red'))
                        count += 1
                    else:
                        wait_time = wait_time * retries
                        print(colored(
                            'Failed to transfer:\n{0}\nRetry {1}/{2} after {3} seconds'
                            .format(response.text, retries, max_retries, wait_time),
                            'red'))
                        time.sleep(wait_time)
            except Exception as e:
                print(colored(e, 'red'))
                retries = retries + 1
                if retries < max_retries:
                    print(colored('Retrying ({0}/{1})...'.format(retries, max_retries), 'yellow'))
                else:
                    success = True
                    print(colored('Max retries exceeded. Skipping.', 'yellow'))


def transfer_me621_by_search(config):
    posts, _ = search_e621_by_tags(config['me621'])
    
    if posts == None or len(posts) == 0:
        return

    keep_tags = True
    if confirm_no('Keep original tags?'):
        keep_tags = False
    print()
    
    to_add: str = input('Add tags:\n').strip()
    print()

    to_add_list: List[str] = []
    if to_add != '':
        to_add_list = str.split(to_add, ' ')
    
    rating: str = input('Rating (Leave blank to keep original):')
    rating = rating.lower()
    
    count = 1
    max_retries = config['max_retries']
    total_posts = len(posts)

    for post in posts:
        print('({0}/{1}) Transferring post {2}...'.format(count, total_posts, post['id']))

        if keep_tags == False:
            post['tags'] = []

        if len(rating) > 0:
            post['rating'] = rating

        media_dir = config['me621']['media_directory']
        file = post['file']['url'].replace(config['me621']['hostname']+'/data', '')
        file_path = '{0}{1}'.format(media_dir, file)

        if post['rating'].lower() in ['s', 'g', 'general', 'safe']:
            rating = 'g'
        if post['rating'].lower() in ['explicit', 'e', 'm', 'mature']:
            rating = 'm'
        else:
            rating = 'u'

        source_string = '%0A'.join(post['sources'])

        new_tags = []

        if len(post['tags']) > 0:
            new_tags.extend(post['tags']['general'])
            new_tags.extend(post['tags']['artist'])
            new_tags.extend(post['tags']['copyright'])
            new_tags.extend(post['tags']['name'])
            new_tags.extend(post['tags']['demographics'])
            new_tags.extend(post['tags']['invalid'])
            new_tags.extend(post['tags']['meta'])
            new_tags.extend(post['tags']['lore'])
            new_tags.extend(post['tags']['category'])
            new_tags.extend(post['tags']['organization'])
            new_tags.extend(post['tags']['location'])
            new_tags.extend(post['tags']['request'])
            new_tags.extend(post['tags']['genre'])
            new_tags.extend(post['tags']['body'])
            new_tags.extend(post['tags']['hair'])
            new_tags.extend(post['tags']['clothes'])
            new_tags.extend(post['tags']['position'])
            new_tags.extend(post['tags']['action'])
            new_tags.extend(post['tags']['explicit'])
            new_tags.extend(post['tags']['unique'])
            new_tags.extend(post['tags']['form'])
            new_tags.extend(post['tags']['view'])

        new_post = Post(source_string=source_string,
                    tag_list = new_tags,
                    rating=rating,
                    prefix='m621',
                    file_path=file_path,
                    description=post['description'])

        if len(to_add_list) > 0:
            new_post.tags.extend(to_add_list)

        wait_time = 1
        success = False
        retries = 0

        while success == False:
            try:
                response = ps.create_post(config, new_post)
                resp_json = json.loads(response.text)

                if response.status_code == 200:
                    url = urljoin(config['hostname'], resp_json['location'])
                    print(colored('Success! {0}'.format(url), 'green'))
                    success = True
                    count = count + 1
                elif '"reason":"duplicate"' in response.text:
                    print(colored('Duplicate post ({0}). Skipping...'.format(resp_json['post_id']), 'yellow'))
                    success = True
                    count += 1
                else:
                    success = False
                    retries = retries + 1

                    if retries > max_retries:
                        success = True
                        print(colored(
                            'Failed to transfer after {0} retries.\n\t{1}\n\tSkipping...'
                            .format(max_retries, response.text), 
                            'red'))
                        count += 1
                    else:
                        wait_time = wait_time * retries
                        print(colored(
                            'Failed to transfer:\n{0}\nRetry {1}/{2} after {3} seconds'
                            .format(response.text, retries, max_retries, wait_time),
                            'red'))
                        time.sleep(wait_time)
            except Exception as e:
                print(colored(e, 'red'))
                retries = retries + 1
                if retries < max_retries:
                    print(colored('Retrying ({0}/{1})...'.format(retries, max_retries), 'yellow'))
                else:
                    success = True
                    print(colored('Max retries exceeded. Skipping.', 'yellow'))

def rate_posts_by_search(config):
    valid = ['g', 'general', 'm', 'mature', 'u', 'unrated']

    posts, _ = search_e621_by_tags(config)

    if posts == None or len(posts) == 0:
        return
    
    print("Found {0} posts".format(len(posts)))

    rating = ''

    while rating not in valid:
        rating:str = input('Enter rating (leave blank to return):\n')
        rating = rating.lower().strip()
        
        if rating == '' or rating == None:
            return
        elif rating == 'g' or rating == 'general':
            rating = 'general'
        elif rating == 'm' or rating == 'mature':
            rating = 'mature'
        elif rating == 'u' or rating == 'unrated':
            rating = 'unrated'
    
    for post in post:
        post.rating = rating
        response = ps.update_post(config, post)

        
    

    return

def set_rating(config):
    selection: str = ''
    while selection != '0':
        print('Rate posts')
        print('1 - By search ')
        print('2 - By IDs')
        print('3 - By ID range')
        print('0 - Return')
        selection = input('Selection: ')
        print()

        
        if selection == '1':
            rate_posts_by_search(config)
            return
        elif selection == '2':
            #TODO: Delete posts with ids
            print('Not Implemented\n')
            return
        elif selection == '3':
            #TODO: Delete posts posts within range
            print('Not Implemented\n')
            return
    
        
def transfer_media(config):
    selection: str = ''
    while selection != '0':
        print('Transfer media')
        print('1 - By search ')
        print('2 - By IDs')
        print('3 - By ID range')
        print('0 - Return')
        selection = input('Selection: ')
        print()

        if selection == '1':
            transfer_by_search(config)
            return
        elif selection == '2':
            #TODO: Add tags to posts with ids
            print('Not Implemented\n')
            return
        elif selection == '3':
            #TODO: Add tags to posts within range
            print('Not Implemented\n')
            return

def me621_transfer(config):
    selection: str = ''
    while selection != '0':
        print('Transfer from e621')
        print('1 - By search ')
        print('2 - By IDs')
        print('3 - By ID range')
        print('0 - Return')
        selection = input('Selection: ')
        print()

        if selection == '1':
            transfer_me621_by_search(config)
            return
        elif selection == '2':
            #TODO: Add tags to posts with ids
            print('Not Implemented\n')
            return
        elif selection == '3':
            #TODO: Add tags to posts within range
            print('Not Implemented\n')
            return


def delete_szurubooru_posts(config):
    posts, _ = search_szurubooru_by_tags(config)
    
    if posts == None or len(posts) == 0:
        print('No posts found')
        return

    if confirm_no('Scrub posts?'):
        return

    count: int = 1

    for post in posts:
        print('({0}/{1}) Deleting post {2}'.format(count, len(posts), post.id))
        success = ps.delete_szurubooru_post(config, post)
        if success:
            print(colored('Success!'.format(post.id), 'green'))
            count = count + 1
        else:
            print(colored('Failed'.format(post.id), 'red'))
    return

def scrub_e621_duplicates(config):
    postsToScrub, tags = search_e621_by_tags(config['me621'])

    if postsToScrub == None or len(postsToScrub) == 0:
        print('No posts found')
        return

    print('Found {0} posts on me621'.format(len(postsToScrub)))

    if confirm_no('Scrub posts?'):
        return

    count = 0
    deleted = 0
    for post in postsToScrub:
        count = count + 1
        md5: str = post['file']['md5']
        print('Post ({0}/{1}):'.format(count, len(postsToScrub)))
        print('Search: {0}'.format(tags))
        print('md5: {0}'.format(md5))
        duplicatePosts = ps.search_posts(config, 'md5:{0}'.format(md5))

        if len(duplicatePosts) == 0:
            media_dir = config['me621']['media_directory']
            file = post['file']['url'].replace(config['me621']['hostname']+'/data', '')
            file_path = '{0}{1}'.format(media_dir, file)
            md5 = hashlib.md5(open(file_path, 'rb').read()).hexdigest()
            duplicatePosts = ps.search_posts(config, 'md5:{0}'.format(md5))

        print('me621 ID: {0}'.format(post['id']))
        if len(duplicatePosts) >= 1:
            print('e621 ID: {0}'.format(duplicatePosts[0]['id']))
            print('Duplicate: True')
            
            success = ps.delete_post(config['me621'], post)

            if success.status_code == 201:
                deleted = deleted + 1
                print('Deleted: {0}'.format(deleted))
                print(colored('Successfully scrubbed post\n', 'green'))
            else:
                print('Deleted: {0}'.format(deleted))
                print(colored('Failed to scrub post\n', 'red'))
        else:
            print('Deleted: {0}'.format(deleted))
            print('Duplicate: False\n')
    
def manage_posts(config):
    selection: str = ''
    while selection != '0':
        print_menu()
        selection = input('Selection: ')
        print()
        if selection == '1':
            upload_posts(config)
        elif selection == '2':
            # add_tags(config)
            print('Not Implemented\n')
        elif selection == '3':
            #TODO: Remove Tags from Posts
            print('Not Implemented\n')
            # remove_tags(config)
        elif selection == '4':
            #TODO: Delete Posts
            delete_posts(config)
        elif selection == '5':
            #TODO: Add Posts to Favs
            print('Not Implemented\n')
        elif selection == '6':
            set_rating(config)
        elif selection == '7':
            #TODO: Add Posts to Pool
            print('Not Implemented\n')
        elif selection == '8':
            #TODO: Set Parent Post
            print('Not Implemented\n')
        elif selection == '9':
            transfer_media(config)
        elif selection == '10':
            scrub_szurubooru_duplicates(config)
        elif selection == '11':
            delete_szurubooru_posts(config)
        elif selection == '12':
            scrub_e621_duplicates(config)
        elif selection == '13':
            me621_transfer(config)
    return