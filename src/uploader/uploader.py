from itertools import islice
import json
from os import path, walk
from pathlib import Path
import time
from json.decoder import JSONDecodeError
import shutil
import hashlib
from src.models.posts.Post import Post

from termcolor import colored
import src.services.post_service as ps

from src.factories.PostFactory import PostFactory

YES_NO = ['y', 'Y', 'n', 'N']
RATINGS = ['g', 'm', 'u', 'general', 'mature', 'unrated']
VALID_EXTENSIONS = ['.mp4', '.webm', '.jpg', '.jpeg', '.gif', '.png', '.webp']
DUPLICATE_OPTS = ['skip', 'update', 'replace', 's', 'u', 'r']
new_post_data = {}

def get_source():
    source = input('Source: ').lower().strip()

    if source == None or source == '':
        print(colored('No source provided.', 'magenta'))
        return None
    
    return source

def get_failed_directory() -> str:
    directory = input('Failed directory (leave blank to not move files): ').strip()

    if directory == None or directory == '':
        print(colored('No failed directory provided. Will not move failed files.', 'magenta'))
        return None

    print(colored('Failed directory set to: {0}'.format(directory), 'green'))
    return directory

def get_success_directory() -> str:
    directory = input('Success directory (leave blank to not move files): ').strip()

    if directory == None or directory == '':
        print(colored('No success directory provided. Will not move successful files.', 'magenta'))
        return None

    print(colored('Success directory set to: {0}'.format(directory), 'green'))
    return directory

def get_duplicate_option():
    selection = ''
    while selection not in DUPLICATE_OPTS:
        print('Choose how to handle duplicate posts')
        print('Options: skip (s) / update (u) / replace (r)')
        selection = input('Selection: ').lower().strip()
    
    return selection

def get_rating():
    selection = None
    while selection not in RATINGS and selection != '':
        print('Set rating (leave blank for default/metadata value)')
        print('Options: general(g) / mature(m) / unrated(u)')
        selection = input('Rating: ').lower().strip()
        
    selection = selection
    
    if selection == 'g' or selection == 'general':
        return 'g'
    elif selection == 'm' or selection == 'mature':
        return 'm'
    elif selection == 'u' or selection == 'unrated':
        return 'u'
    else:
        return None

def yes_no_confirm(prompt: str) -> bool:
    selection = ''

    while selection not in YES_NO:
        selection = input('{0} (y/n): '.format(prompt))
    
    if selection == 'y' or selection == 'Y':
        return True
    else:
        return False

def move_to_dir(working_dir, new_dir, file):
    relative_path = path.relpath(file, working_dir)
    destination_dir = path.join(new_dir, Path(relative_path).parent)
    destination_path = path.join(destination_dir, Path(relative_path).name)
    metadata_path = file+'.json'

    if not path.exists(destination_dir):
        Path(destination_dir).mkdir(parents=True, exist_ok=True)

    print(colored('Moving file to {0}'.format(destination_path), 'magenta'))
    shutil.move(file, destination_path)
    if path.exists(metadata_path):
        shutil.move(metadata_path, destination_path+'.json')

def get_files(dir_str: str):
    directory = Path(dir_str)
    
    if directory.exists():
        files = []
        for (dirpath, dirnames, filenames) in walk (directory, topdown=False):
            for filename in filenames:
                file_path = path.join(dirpath, filename)
                file, extension = path.splitext(file_path)

                if extension.lower() in VALID_EXTENSIONS:
                    files.append(file_path)
        files.sort()
        print(colored('Found {0} files'.format(len(files)), 'magenta'))
        return files
    else:
        print(colored('No files found', 'yellow'))
        return None
    
def get_start():
    start = ''

    try:
        start = input('Start at (blank = 1): ')
        return int(start) - 1
    except:
        if start.strip().lower() == '':
            print(colored('Starting at file 1', 'magenta'))
        else:
            print(colored('Invalid number. Starting at 1', 'red'))
        return 0
    
def get_md5(file):
    hash_md5 = hashlib.md5()

    with open(file, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()
    
def delete_old_e621(old_config, file):
    try:
        md5 = get_md5(file)
        posts = ps.search_posts(old_config, 'md5:{0}'.format(md5))
        if posts and len(posts) > 0:
            post = posts[0]
            print(colored('Deleting old post with id {0} and md5:{1}'.format(post['id'], md5), 'magenta'))
            response = ps.delete_post(old_config, post)
            if response.status_code == 201:
                print(colored('Successfully deleted old post', 'green'))
            else:
                print(colored('Failed to delete old post', 'red'))
    except Exception as e:
        print(colored('Error occurred while trying to delete old post: {0}'.format(e), 'red'))

def get_e621_post_tags(post):

        new_tags = []
        new_tags.extend(post['tags']['action'])
        new_tags.extend(post['tags']['adornment'])
        new_tags.extend(post['tags']['artist'])
        new_tags.extend(post['tags']['attire'])
        new_tags.extend(post['tags']['body'])
        new_tags.extend(post['tags']['category'])
        new_tags.extend(post['tags']['contributor'])
        new_tags.extend(post['tags']['copyright'])
        new_tags.extend(post['tags']['creature'])
        new_tags.extend(post['tags']['demographics'])
        new_tags.extend(post['tags']['entity'])
        new_tags.extend(post['tags']['explicit'])
        new_tags.extend(post['tags']['expression'])
        new_tags.extend(post['tags']['flora'])
        new_tags.extend(post['tags']['form'])
        new_tags.extend(post['tags']['garment'])
        new_tags.extend(post['tags']['general'])
        new_tags.extend(post['tags']['genre'])
        new_tags.extend(post['tags']['group'])
        new_tags.extend(post['tags']['hair'])
        new_tags.extend(post['tags']['invalid'])
        new_tags.extend(post['tags']['lore'])
        new_tags.extend(post['tags']['medium'])
        new_tags.extend(post['tags']['meta'])
        new_tags.extend(post['tags']['name'])
        new_tags.extend(post['tags']['object'])
        new_tags.extend(post['tags']['other'])
        new_tags.extend(post['tags']['position'])
        new_tags.extend(post['tags']['request'])
        new_tags.extend(post['tags']['role'])
        new_tags.extend(post['tags']['setting'])
        new_tags.extend(post['tags']['studio'])
        new_tags.extend(post['tags']['substance'])
        new_tags.extend(post['tags']['unique'])
        new_tags.extend(post['tags']['view'])

        return new_tags


def handle_duplicate_post(config, option, old_id, count, new_post, keep_metadata) -> bool:

    if option == 'skip' or option == 's':
        print(colored('Duplicate post ({0}). Skipping...'.format(old_id), 'yellow'))
        return True, count + 1
    if option == 'update' or option == 'u':
        print(colored('Duplicate post ({0}).\nFetching original...'.format(old_id), 'magenta'))
        
        old_posts = []
        if new_post.category == 'reddit':
            old_posts = ps.search_posts(config, 'id:{0}'.format(old_id))
            if len(old_posts) > 0 and new_post.source in old_posts[0]['sources']:
                old_posts = []
        else:
            old_posts = ps.search_posts(config, 'id:{0} -{1}_(source)'.format(old_id, new_post.category))

        if len(old_posts) > 0:
            original = old_posts[0]
            post = {
                'old_source': '',
                'source': '',
                'description': '',
                'old_description': ''
            }

            original_tags = get_e621_post_tags(original)

            if 'tagme' in original_tags:
                old_tag_string = ' '.join(original_tags).strip()
                new_tag_string = ' '.join(new_post.tags).strip()
                updated_tag_string = '{0} {1}'.format(old_tag_string, new_tag_string)

                post['old_tag_string'] = old_tag_string
                post['tag_string'] = updated_tag_string

            original_source_string = '%0A'.join(original['sources'])
            new_sources = ''
            if original_source_string == '':
                new_sources = new_post.source
            else:
                new_sources = '{0}%0A{1}'.format(original_source_string, new_post.source)

            if original['description'] == None or original['description'] == '':
                post['description'] = new_post.description
                post['old_description'] = original['description']

            post['source'] = new_sources
            post['old_source'] = original_source_string
            response = ps.update_post(config, original['id'], post)

            if response.status_code == 200:
                print(colored('Successfully updated post {0}'.format(old_id), 'green'))
                return True, count + 1
            else:
                print(colored('Failed to update post {0}\n{1}'.format(old_id, response.text), 'red'))
                return False, count
            
        else:
            print(colored('Duplicate source. Skipping...', 'magenta'))
            return True, count + 1
    elif option == 'replace' or option == 'r':
        print(colored('Duplicate post ({0}).\nFetching original...'.format(old_id), 'magenta'))

        old_posts = []
        if new_post.category == 'reddit':
            old_posts = ps.search_posts(config, 'id:{0}'.format(old_id))
            if len(old_posts) > 0 and new_post.source in old_posts[0]['sources']:
                old_posts = []
        else:
            old_posts = ps.search_posts(config, 'id:{0} -{1}_(source)'.format(old_id, new_post.category))

        if len(old_posts) > 0:
            original = old_posts[0]

            if keep_metadata:
                tags = get_e621_post_tags(original)
                new_post.tags.extend(tags)

                new_post.rating = original['rating']

                if original['description'] != None and original['description'].strip() != '':
                    new_post.description = original['description']

                if len(original['sources']) != 0:
                    old_sources = '%0A'.join(original['sources'])
                    new_post.source = '{0}%0A{1}'.format(new_post.source, old_sources)

            new_post_data = new_post
                
            print(colored('Deleting original post ({0})'.format(original['id']), 'magenta'))
            ps.delete_post(config, original)            

            print(colored('Uploading...', 'magenta'))
            response = ps.create_post(config, new_post_data)
            resp_json = json.loads(response.text)

            if response.status_code == 200:
                print(colored('Successfully replaced post! {0}'.format(resp_json['location']), 'green'))
                return True, count + 1
            else:
                # TODO: Retries
                print(colored('Failed to upload!\n{0}'.format(response.text), 'red'))
                return False, count

        else:
            print(colored('Duplicate source. Skipping...', 'magenta'))
            return True, count + 1

    return False, count

def upload_directory(config):
    dir_str = input('\nDirectory: ')
    files = get_files(dir_str)
    
    if files:
        start = get_start()
        metadata = yes_no_confirm('Include metadata?')
        extra_tags = input('Add tags: ')
        print()
        rating = get_rating()
        total_files = len(files)
        source = get_source()
        delete_old = yes_no_confirm('Delete old post on e621?')
        print()
        duplicate_option = get_duplicate_option()
        keep_metadata = False

        if duplicate_option in ['replace', 'r']:
            keep_metadata = yes_no_confirm('Keep metadata?')


        fail_directory = get_failed_directory()
        success_directory = get_success_directory()
        max_retries = config['max_retries']
        max_timeout = config['max_timeout']

        continue_upload = yes_no_confirm('Continue?')
        if not continue_upload:
            print(colored('Aborting upload', 'yellow'))
            return
        
        count = start + 1
        for file in islice(files, start, None):
            time.sleep(0.2)
            print('({0}/{1}) - {2}'.format(count, total_files, file) )
            post_factory = PostFactory()
            post = post_factory.create(file, metadata, rating, extra_tags, source)
            new_post_data = None
            wait_time = 1
            retries = 0
            success = False
            while success == False:
                try:
                    response = None
                    if new_post_data == None:
                        response = ps.create_post(config, post)
                    else:
                        response = ps.create_post(config, new_post_data)
                    resp_json = json.loads(response.text)
                    
                    if response.status_code == 200:
                        print(colored('Success! {0}'.format(resp_json['location']), 'green'))
                        if delete_old: delete_old_e621(config['me621'], file)
                        if success_directory: move_to_dir(dir_str, success_directory, file)
                        success = True
                        count = count + 1
                    elif '"reason":"duplicate"' in response.text:
                        success, count = handle_duplicate_post(config, duplicate_option, resp_json['post_id'], count, post, keep_metadata)
                        if success and delete_old: delete_old_e621(config['me621'], file)
                        if success and success_directory: move_to_dir(dir_str, success_directory, file)
                    elif 'only jpg, png, gif, webm, mp4, and webp files are allowed' in response.text:

                        if 'application/x-matroska' in response.text:
                            print(colored('Invalid format (application/x-matroska).'.format(response.text), 'red'))
                        elif 'image/webp' in response.text:
                            print(colored('Invalid image format (image/webp).'.format(response.text), 'red'))
                        else:
                            print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'video container/codec' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'File is corrupt' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'too small' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'too large' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    else:
                        success = False
                        retries += 1
                        
                        if retries >= max_retries:
                            success = True
                            print(colored(
                                'Failed to upload after {0} retries.\n\t{1}\n\tSkipping...'
                                .format(max_retries, response.text), 
                                'red'))
                            if fail_directory: move_to_dir(dir_str, fail_directory, file)
                            count += 1
                        else:
                            wait_time = wait_time * retries
                            
                            if wait_time > max_timeout:
                                wait_time = max_timeout
                            
                            print(colored(
                                'Failed to upload:\n{0}\nRetry {1}/{2} after {3} seconds'
                                .format(response.text, retries, max_retries, wait_time),
                                'red'))
                            time.sleep(wait_time)
                except JSONDecodeError as e:
                    print(colored('Error decoding response JSON\n{0}\n'.format(e), 'red'))
                    retries += 1
                    success = False
                    wait_time = wait_time * retries
                    print(colored('Retrying in {0} seconds...'.format(wait_time), 'red'))
                    time.sleep(wait_time)
                except Exception as e:
                    print(colored('Unknown error\n\n{0}'.format(e), 'red'))
                    retries += 1
                    success = False
                    time.sleep(wait_time)
                    

    
def upload_file(config):
    file_str = input('File: ')
    filepath = Path(file_str)
    
    if filepath.exists():
        metadata = yes_no_confirm('Include metadata?')
        extra_tags = input('Add tags: ')
        rating = get_rating()
        source = input('Source: ')
        
        
        
        
    else:
        print(colored('File Not Found!'), 'red')