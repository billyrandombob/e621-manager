from itertools import islice
import json
from os import path, walk
from pathlib import Path
import time
from json.decoder import JSONDecodeError
import shutil
import hashlib

from termcolor import colored
import src.services.post_service as ps

from src.factories.PostFactory import PostFactory

YES_NO = ['y', 'Y', 'n', 'N']
RATINGS = ['g', 'm', 'u', 'general', 'mature', 'unrated']
VALID_EXTENSIONS = ['.mp4', '.webm', '.jpg', '.jpeg', '.gif', '.png', '.webp']

def get_source():
    source = input('Source: ').lower().strip()

    if source == None or source == '':
        print(colored('No source provided.', 'yellow'))
        return None
    
    return source

def get_failed_directory() -> str:
    directory = input('Failed directory (leave blank to not move files): ').strip()

    if directory == None or directory == '':
        print(colored('No failed directory provided. Will not move failed files.', 'yellow'))
        return None

    print(colored('Failed directory set to: {0}'.format(directory), 'green'))
    return directory

def get_duplicate_option():
    option = ''

    while option not in ['skip', 'update', 'delete', 'replace', 's', 'u', 'd', 'r']:
        option = input('Duplicate post option [skip (s), update (u), delete (d), replace (r)]: ').lower().strip()
    
    return option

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

def move_to_failed_dir(working_dir, fail_dir, file):
    relative_path = path.relpath(file, working_dir)
    destination_dir = path.join(fail_dir, Path(relative_path).parent)
    destination_path = path.join(destination_dir, Path(relative_path).name)
    metadata_path = file+'.json'

    if not path.exists(destination_dir):
        Path(destination_dir).mkdir(parents=True, exist_ok=True)

    print(colored('Moving file to {0}'.format(destination_path), 'yellow'))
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
        print('Found {0} files'.format(len(files)))
        return files
    else:
        print('No files found')
        return None
    
def get_start():
    start = ''

    try:
        start = input('Start at (blank = 1): ')
        return int(start) - 1
    except:
        if start.strip().lower() == '':
            print(colored('Starting at file 1', 'green'))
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
            print(colored('Deleting old post with id {0} and md5:{1}'.format(post['id'], md5), 'yellow'))
            response = ps.delete_post(old_config, post)
            if response.status_code == 201:
                print(colored('Successfully deleted old post', 'green'))
            else:
                print(colored('Failed to delete old post', 'red'))
    except Exception as e:
        print(colored('Error occurred while trying to delete old post: {0}'.format(e), 'red'))

def handle_duplicate_post(config, option, post_id, retries) -> bool:

    if option == 'skip' or option == 's':
        print(colored('Duplicate post ({0}). Skipping...'.format(post_id), 'yellow'))
        return True, retries + 1
    if option == 'update' or option == 'u':
        # get original post and metadata
        # add new tags
        # add new source if provided
        # add description if provided and original description is blank
        # update post with new metadata
        return True, retries + 1
    elif option == 'delete' or option == 'd':
        print('Duplicate post ({0}). Deleting original post and retrying upload...'.format(post_id))
        original = ps.search_posts(config, 'id:{0}'.format(post_id))
        response = ps.delete_post(config, original[0])
        if response.status_code == 201:
            print(colored('Successfully deleted original post {0}'.format(post_id), 'green'))
            return False, retries
        else:
            print(colored('Failed to delete original post {0}'.format(post_id), 'red'))
            print(colored('Response:\n{0}'.format(response.text), 'red'))
            return False, retries + 1
    elif option == 'replace' or option == 'r':
        # get original metadata
        # delete original
        # upload new with original metadata
        return True, retries

    return False, retries + 1

def upload_directory(config):
    dir_str = input('Directory: ')
    files = get_files(dir_str)
    
    if files:
        start = get_start()
        metadata = yes_no_confirm('Include metadata?')
        extra_tags = input('Add tags: ')
        rating = get_rating()
        total_files = len(files)
        source = get_source()
        delete_old = yes_no_confirm('Delete old post on e621?')
        duplicate_option = get_duplicate_option()
        fail_directory = get_failed_directory()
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
            
            wait_time = 1
            retries = 0
            success = False
            while success == False:
                try:
                    response = ps.create_post(config, post)
                    resp_json = json.loads(response.text)
                    
                    if response.status_code == 200:
                        print(colored('Success! {0}'.format(resp_json['location']), 'green'))
                        if delete_old:
                            delete_old_e621(config['me621'], file)
                        success = True
                        count = count + 1
                    elif '"reason":"duplicate"' in response.text:
                        success, count = handle_duplicate_post(config, duplicate_option, resp_json['post_id'], count)
                        if success and delete_old:
                            delete_old_e621(config['me621'], file)
                    elif 'only jpg, png, gif, webm, mp4, and webp files are allowed' in response.text:

                        if 'application/x-matroska' in response.text:
                            print(colored('Invalid format (application/x-matroska).'.format(response.text), 'red'))
                        elif 'image/webp' in response.text:
                            print(colored('Invalid image format (image/webp).'.format(response.text), 'red'))
                        else:
                            print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_failed_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'video container/codec' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_failed_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'File is corrupt' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_failed_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'too small' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_failed_dir(dir_str, fail_directory, file)
                        success = True
                        count += 1
                    elif 'too large' in response.text:
                        print(colored(response.text, 'red'))
                        print(colored('Skipping...', 'yellow'))
                        if fail_directory: move_to_failed_dir(dir_str, fail_directory, file)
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
                            if fail_directory: move_to_failed_dir(dir_str, fail_directory, file)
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