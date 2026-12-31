"""Release-build smoke check. Read-only, no installation or game access."""
import urllib.request
import manager_update
import sixm

def main():
    req=urllib.request.Request(manager_update.API,headers={'User-Agent':'VODKA-Profile-Manager/1.0','Accept':'application/vnd.github+json'})
    try:
        with urllib.request.build_opener(sixm.SafeRedirect()).open(req,timeout=25) as response:
            print('RC8 legacy HTTPS request:',response.status)
    except Exception as ex:
        print('RC8 legacy HTTPS request failed:',type(ex).__name__,str(ex))
    release=manager_update.check('1.0.0-rc.7')
    if release is None:
        raise RuntimeError('Expected a verified published RC8 or later.')
    print('RC9 native HTTPS verified release:',release.tag)

if __name__=='__main__':main()
