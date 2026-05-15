import requests

url = "https://unfaced-billie-nonflirtatious.ngrok-free.dev/whatsapp"
data = {"Body": "Hello"}

response = requests.post(url, data=data)
print(response.text)
