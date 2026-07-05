import requests

url = 'http://localhost:8000/auth/login'
data = {'email': 'testuser@example.com', 'password': 'TestPassword123'}

response = requests.post(url, json=data)
response_data = response.json()
print(f'Response: {response_data}')

token = response_data.get('access_token')
print(f'Token: {token}')
