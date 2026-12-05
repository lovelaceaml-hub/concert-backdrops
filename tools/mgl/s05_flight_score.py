"""Camera excursions in score seconds, local scale in metres and bank direction."""
ROUTES = [
    (8, 16, 0.69, 1),
    (31.7, 44.8, 0.72, -1),
    (65, 75, 1.2, 1),
    (94, 109, 1.4, -1),
    (133.4, 140.8, 1.8, 1),
]
PALETTE = ((1.47, 0.84, 0.4), (0.96, 0.25, 0.7))
HOLDS = [(18.72, 24.65), (25.85, 31.25), (45.25, 50.95), (51.5, 57.2), (58.6, 64.3), (77.75, 84.15), (86.2, 92.8), (111.5, 117.3), (118.4, 124.2), (126.3, 133.0), (141.2,146.95)]

# The heading belongs to the first petal. Each reply follows the gesture.
PAGES = [
 (18.72,24.65,"Greeting",["How are you?"],False,-1,"FF4B5A"),
 (25.85,31.25,"",["The first phrase to peace."],True,1,"FF4B5A"),
 (45.25,50.95,"Encouragement",["I'll pray (or root) for you."],False,1,"A768FF"),
 (51.5,57.2,"",["Everything will go well."],False,-1,"A768FF"),
 (58.6,64.3,"",["Offer sincere support","and encouragement."],True,1,"A768FF"),
 (77.75,84.15,"Consideration",["Can I give you a hand","with anything?"],False,-1,"FF56AA"),
 (86.2,92.8,"",["Consideration begins with paying","attention to those around you."],True,1,"FF56AA"),
 (111.5,117.3,"Compliment",["You're amazing."],False,1,"304D9B"),
 (118.4,124.2,"",["You're doing great!"],False,-1,"304D9B"),
 (126.3,133.0,"",["Warm compliments bring","happiness to both sides."],True,1,"304D9B"),
 (141.2,146.95,"",["Today, achieve peace through","the ‘Words of Mother's Love.’"],True,-1,"FFAF4C"),
]
