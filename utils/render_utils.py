def get_user_info(sp):
    me = sp.current_user()
    print(me)
    username = me.get('display_name')
    id = me.get('id')
    images = me.get('images', []) # get [] instead of None if no images
    if (images[0]['url']):
        profile_pic = images[0]['url'];
    else:
        profile_pic = ""
    
    return username, id, profile_pic