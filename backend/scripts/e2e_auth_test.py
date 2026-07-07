import urllib.request, json

def post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())

login = post('http://127.0.0.1:8000/api/login', {'username': 'e2e_user1', 'password': 'pass123'})
print('token:', login['access_token'])
req = urllib.request.Request('http://127.0.0.1:8000/api/users', headers={'Authorization': 'Bearer ' + login['access_token']})
with urllib.request.urlopen(req) as r:
    users = json.loads(r.read().decode())
    print('users_count=', len(users))
