"""
Reply templates for Facebook Page Comment Responder.
Contains 25+ natural, human-sounding variations to prevent spam detection.
"""

# General reply variations (Without link)
GENERAL_REPLIES_NO_LINK = [
    "Hey {name}, thanks so much for checking this out! Appreciate your support 🙌",
    "Great point, {name}! So glad you enjoyed the post.",
    "Appreciate you stopping by, {name}! Hope you have an awesome week ahead 🌟",
    "Thanks for the love, {name}! Really glad this resonated with you.",
    "Hey {name}! Always good to see you in our community 😊",
    "Thanks for dropping a comment, {name}! Let us know if you'd like more content like this.",
    "Much appreciated, {name}! Means a lot to our team.",
    "Hey {name}, spot on! Hope you're having a productive day 🚀",
    "Thanks for chiming in, {name}! Totally agree with you.",
    "Love this feedback, {name}! Thank you for being here 🙏",
    "Hey {name}, thanks for the comment! Wishing you all the best ✨",
    "Awesome to hear from you, {name}! Stay tuned for more updates soon.",
    "Thank you {name}! Glad you found this interesting 😊",
    "Couldn't agree more, {name}! Thanks for engaging with us.",
    "Hey {name}, thanks for taking the time to share your thoughts! 💡",
]

# Reply variations with a link (used ~1 in 3 times or when user asks for info/link)
REPLIES_WITH_LINK = [
    "Hey {name}! For more details, feel free to check this out: {link} 🚀",
    "Thanks for asking, {name}! You can explore the full breakdown right here: {link} 🙌",
    "Hey {name}! We put together a full guide on this here: {link} — hope it helps!",
    "Appreciate your interest, {name}! Grab all the info right here: {link} ✨",
    "Hey {name}, take a look at the link here for everything you need: {link}",
    "Thanks {name}! Here is the direct link to check it out: {link} 🔗",
    "Hey {name}! If you want to dive deeper, take a look here: {link} 😊",
    "Glad you're curious, {name}! All the details are published here: {link} 🌟",
    "Hey {name}, here is the link with all the specifics: {link} Let us know if you have questions!",
    "Awesome question, {name}! You can find more info right here: {link} 💡",
]

# Question / Interest triggers (when commenter asks for link, price, info, etc.)
KEYWORD_TRIGGERS = [
    "link", "info", "details", "how", "price", "cost", "where", "interested", 
    "join", "website", "more", "guide", "sign up", "signup", "buy", "access"
]
