import urllib.request, json, traceback

def post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req) as r:
            return r.read().decode()
    except Exception as e:
        try:
            return e.read().decode()
        except Exception:
            return str(e)

print('register ->')
print(post('http://127.0.0.1:8000/api/register', {'username': 'e2e_user1', 'password': 'pass123'}))
print('login ->')
print(post('http://127.0.0.1:8000/api/login', {'username': 'e2e_user1', 'password': 'pass123'}))
