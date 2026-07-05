import requests

url = 'http://localhost:8000/auth/register'
data = {'email': 'testuser@example.com', 'password': 'TestPassword123', 'name': 'Test User'}

response = requests.post(url, json=data)
print(response.json())
