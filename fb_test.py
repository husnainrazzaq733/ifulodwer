import requests

# 1. Yahan apni dono cheezein likhi hain
PAGE_ID = "645069925352940"
PAGE_TOKEN = "EAAV50rCtI3IBRk6D2rkmH9lGmfjYjHBxxyH2vs7iKulGdLeZAIud7tsJ5h0Se7c0eOmkwVu5c3wN3TF7ny4XN7ZCI771prQTUPLdL90WQ1yHxC9kWLiFr4LtRSzbNjIzYMowdNqLfFhCW89NvARHyivXk7R3V5tcCJDKZAaI3c0ZCk9JlqsV0cdrxxpQZBw6u0NStxZCcq"

# 2. Ye wo message hai jo Page par post hoga
post_message = "Assalam o Alaikum! Yeh mere Python Bot ki pehli Auto-Post hai. 🤖🚀"

# 3. Facebook Graph API ka link
url = f"https://graph.facebook.com/v20.0/{PAGE_ID}/feed"

# 4. Data jo Facebook ko bhejna hai
payload = {
    'message': post_message,
    'access_token': PAGE_TOKEN
}

# 5. Post request bhejna
print("Post ki ja rahi hai...")
response = requests.post(url, data=payload)

# 6. Natija (Result) check karna
if response.status_code == 200:
    print("Zabardast! Aapki post kamyabi se Facebook par lag gayi hai.")
    print("Response ID:", response.json().get('id'))
else:
    print("Kuch masla hai. Error details ye hain:")
    print(response.json())
