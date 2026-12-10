# Milestone 5 theme review (themes-v1)

Clustered locally on verified evidence quotes (full text only as fallback). Counts are labelled items in each pass; **label sample sizes** per source: appstore 429, play 2,500, reddit 58, trustpilot 14, youtube 905 (Play is a 2,500-item sample of 4,930). ⚠ = one source is more than 80% of a theme's members.

## Pass A: Reasons (failure, fulfilment, price and other non-repeat signals)

| theme | label | driver group | appstore | play | reddit | trustpilot | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A00 | Repeated pro rescheduling and cancellations with unresolved support | experience_failure | 5 | 84 | 0 | 1 | 185 | 275 | no |  | hai, nahi, se, ke, bhi, hi |
| A01 | Cleaning visits damaged fixtures or left work half-done | experience_failure | 24 | 131 | 7 | 3 | 60 | 225 | no |  | cleaning, water, bathroom, clean, kitchen, damaged |
| A02 ⚠ | Bookings cancelled or rescheduled at last minute without notice | experience_failure | 19 | 118 | 1 | 2 | 3 | 143 | yes | last_minute_cancel_or_reschedule_without_notice | booking, cancelled, cancel, cancelled booking, moment, cancel booking |
| A03 ⚠ | Prices feel too high versus local alternatives | price | 23 | 109 | 1 | 0 | 3 | 136 | no |  | high, charges, price, higher, cost, charge |
| A04 ⚠ | No human support; stuck in AI chatbot loops | experience_failure | 19 | 104 | 0 | 0 | 2 | 125 | no |  | ai, chat, bot, human, customer, useless |
| A05 | App crashes or stops working, blocking booking | fulfilment_failure | 21 | 91 | 3 | 0 | 4 | 119 | no |  | app, apps, location, book, uninstalling, screen |
| A06 | No reachable human customer care number or helpline | experience_failure | 14 | 87 | 2 | 1 | 13 | 117 | no |  | customer, care, customer care, support, number, customer support |
| A07 ⚠ | Professional no-show or very late arrival | experience_failure | 14 | 80 | 0 | 1 | 1 | 96 | no |  | late, professional, arrived, time, didnt, showed |
| A08 | Fix fails soon after visit; warranty ends | experience_failure | 10 | 37 | 1 | 0 | 27 | 75 | no |  | warranty, days, filter, stopped, stopped working, 10 |
| A09 | Refunds delayed, partial or never issued after cancellation | experience_failure | 14 | 42 | 0 | 2 | 6 | 64 | no |  | refund, refunded, paid, money, refund money, deducted |
| A10 | Service not offered in customer's area or city | fulfilment_failure | 11 | 44 | 0 | 0 | 5 | 60 | no |  | area, available, service available, clap, urban clap, urban |
| A11 ⚠ | Unneeded AC gas top-ups and quick post-service failure | experience_failure | 4 | 46 | 1 | 0 | 6 | 57 | no |  | ac, gas, technician, service ac, ac service, leakage |
| A12 | Technician no-show, late arrival or early exit | experience_failure | 9 | 32 | 0 | 0 | 5 | 46 | no |  | technician, job, installation, hour, minutes, technician came |
| A13 | Unprofessional, rude or arrogant professionals | experience_failure | 7 | 35 | 0 | 0 | 2 | 44 | no |  | professionals, unprofessional, professional, rude, extremely, arrogant |
| A14 ⚠ | Support unresponsive and complaints left unresolved | experience_failure | 3 | 35 | 0 | 1 | 3 | 42 | no |  | resolution, response, calls, team, proper resolution, bothered |
| A15 | Perceived as a scam or cheating company | experience_failure | 8 | 26 | 0 | 0 | 8 | 42 | yes | perceived_scam_or_fraud | money, scam, fraud, gold, fraud company, lost |
| A16 ⚠ | Unexpected extra charges above quoted or estimated price | price | 2 | 34 | 0 | 0 | 5 | 41 | no |  | rs, charged, unfair, cost, 200, charging |
| A17 | Cannot reach UC support to resolve issues | experience_failure | 6 | 25 | 3 | 0 | 7 | 41 | no |  | uc, use uc, dont buy, buy, use, dont |
| A18 ⚠ | Unexpected cancellation and inspection fees felt unfair | price | 4 | 32 | 0 | 0 | 1 | 37 | no |  | cancellation, fee, charge, cancellation fee, charges, charged |
| A19 | Hit-and-miss quality and limited pro availability | experience_failure | 4 | 27 | 1 | 0 | 3 | 35 | no |  | better, services, good, areas, quality, need |
| A20 ⚠ | No slots available when customers try to book | fulfilment_failure | 3 | 26 | 0 | 0 | 0 | 29 | no |  | slots, slots available, available, slot, select, days |
| A21 | Unspecified poor service with no concrete reason | other | 6 | 20 | 0 | 0 | 3 | 29 | yes | unspecified_poor_service | poor, pathetic, poor service, service, service customer, disappointing |
| A22 | Blanket 'worst service' verdict, mainly on customer care | experience_failure | 5 | 20 | 0 | 0 | 4 | 29 | no |  | worst, worst customer, service worst, support worst, worst service, customer |
| A23 ⚠ | Charged upfront or extra without service delivered | price | 3 | 22 | 0 | 0 | 1 | 26 | yes | charged_without_service_delivered | pay, service, money, charged, services, pay services |
| A24 | Repeated last-minute rescheduling without customer consent | experience_failure | 7 | 12 | 0 | 0 | 1 | 20 | no |  | reschedule, rescheduled, getting rescheduled, getting, day, schedule |
| A25 | Maid cancels or fails to show after booking | experience_failure | 3 | 16 | 0 | 1 | 0 | 20 | no |  | maid, cancelled, visited, maids, booking, come |

### A00 Repeated pro rescheduling and cancellations with unresolved support
Customers say pros keep rescheduling or cancelling after payment, and one says money was kept after the booking was cancelled. Support does not resolve it: one reports about 40 calls with no solution, another finds no customer care number reachable, so they lose trust and stop booking.  
Closes codes: ['pro_behaviour_or_punctuality', 'support_unreachable_or_chat_loop', 'support_or_refund_pain', 'quality_issue'] · nodes ['N2'] · code mix {"quality_issue": 56, "price_perceived_high": 55, "pro_behaviour_or_punctuality": 52, "diy": 41, "other_emergent": 35, "post_service_failure_or_after_sales": 27, "support_unreachable_or_chat_loop": 22, "support_or_refund_pain": 21}
- `a85282d7` (appstore, quote verified): "sab number band hai cc ke kaise help mang sakte hai"
- `31fc9580` (appstore, quote verified): "appointment ka mtlb he kya hai if person re-schedule he krta rhega?"
- `bfccf0bc` (play, quote verified): "khud he cansal kar diya enhone or paisa kha gai 768 rs"
- `580f00d6` (play, quote verified): "paise do uske baad reschedule krte raho"
- `92f7eda4` (play, quote verified): "kam kam se kam 40 call inko kar chuka hu koi samadhan nahi koi solution nahi"

### A01 Cleaning visits damaged fixtures or left work half-done
Customers say cleaners used the wrong chemicals or were careless, which damaged taps, tiles, fittings and polish, and some say the bathrooms and kitchens were left unfinished or oily. Because the visit can leave their property worse off, customers are unlikely to book cleaning again, and they often do not know who will cover the damage.  
Closes codes: ['damage_or_safety', 'quality_issue', 'post_service_failure_or_after_sales'] · nodes ['N2'] · code mix {"quality_issue": 107, "pro_behaviour_or_punctuality": 51, "damage_or_safety": 48, "support_or_refund_pain": 47, "price_perceived_high": 34, "diy": 32, "post_service_failure_or_after_sales": 31, "rigid_scope_vs_flexible_local": 19}
- `05c25569` (appstore, quote verified): "One of their expert deep cleaned the bathrooms but left lot of work unattended."
- `02d93e26` (appstore, quote verified): "The cleaning person spilled over excess cleaning acid over the bathroom tiles and damaged tiles."
- `76510e7f` (play, quote verified): "tap of wash basin done damaged due to neglegency of cleaner. who will bear this."
- `566e4c10` (play, quote verified): "spoiled my bathroom taps while cleaning the bathroom and walls while AC servicing"
- `77f8987e` (trustpilot, quote verified): "He applied incorrect chemical on all faucets and chrome plates that damaged the polish of my Geberit and Grohe branded bathroom fittings."

### A02 Bookings cancelled or rescheduled at last minute without notice ⚠ play 83%
Customers say Urban Company cancelled or rescheduled their booking, often at the time of service and without any prior information, so they waited or lost their time. This makes them feel the platform is unreliable and unlikely to rebook, even when the need is still there.  
Closes codes: ['pro_behaviour_or_punctuality', 'slot_or_availability_issue', 'support_unreachable_or_chat_loop'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 101, "app_or_booking_friction": 57, "support_or_refund_pain": 42, "slot_or_availability_issue": 29, "support_unreachable_or_chat_loop": 23, "price_perceived_high": 15, "quality_issue": 8, "other_emergent": 4}
- `55ddf902` (appstore, quote verified): "you have now cancelled my booking altogether"
- `3b8b2f00` (appstore, quote verified): "booked in advance cancelled at the time of service, i waited and wasted my time"
- `e8297628` (play, quote verified): "at the last moment they cancel the booking without any prior information"
- `a3e292ac` (reddit, quote verified): "these folks rescheduled my booking the first time without informing me. Rescheduled my second booking and the third time it was no show."
- `2515a62b` (trustpilot, quote verified): "This is a company that cancel the very last minute and leave you in the ditch."

### A03 Prices feel too high versus local alternatives ⚠ play 80%
Customers say UC charges, service costs and annual AMC fees are much higher than local providers or other apps, and some say prices rise unpredictably or the real cost is hard to follow. Because a high or opaque price makes UC feel like a poor value for routine needs, customers choose cheaper alternatives and do not rebook.  
Closes codes: ['price_perceived_high', 'went_to_local_provider', 'transparent_upfront_price'] · nodes ['N6'] · code mix {"price_perceived_high": 134, "quality_issue": 16, "pro_behaviour_or_punctuality": 15, "went_to_local_provider": 9, "app_or_booking_friction": 8, "slot_or_availability_issue": 8, "support_or_refund_pain": 7, "other_emergent": 4}
- `6431a9d4` (appstore, quote verified): "Why is the price going up and down so much"
- `76d5c38f` (appstore, quote verified): "High charges on each service. Better not to use this"
- `0afaca98` (play, quote verified): "charges are so much high. More than local service"
- `b0cd7733` (play, quote verified): "Too much overhead costs with confusing actual cost"
- `bc1e1760` (reddit, quote verified): "on average they cost twice for few services I was looking for compared to my local society guy"

### A04 No human support; stuck in AI chatbot loops ⚠ play 83%
Customers say they cannot reach a human at Urban Company, only an AI bot that does not understand their problem and repeats canned answers. Without a way to get a person to resolve issues, they are unlikely to trust UC enough to book again within 90 days.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain'] · nodes ['N2'] · code mix {"support_unreachable_or_chat_loop": 120, "pro_behaviour_or_punctuality": 38, "app_or_booking_friction": 31, "support_or_refund_pain": 25, "price_perceived_high": 15, "quality_issue": 9, "post_service_failure_or_after_sales": 7, "slot_or_availability_issue": 5}
- `992a71a9` (appstore, quote verified): "Unable to reach a human incase ur chatbot doesn’t work sensibly"
- `8321b605` (play, quote verified): "no customer care available there's just a chat bot and it's giving same answers after every problem"
- `8dab426e` (appstore, quote verified): "The customer support system is awful, the AI bot is useless and there is no human service available to chat/call."
- `bf3c965c` (youtube, quote verified): "you're forced to deal with a useless AI bot that just spits out tracking numbers and canned replies"
- `4bf6f24a` (youtube, quote verified): "you chat with an AI, that AI is repeatedly give u the same answer"

### A05 App crashes or stops working, blocking booking
Customers say the app freezes, hangs, shows 'temporarily unavailable', or stops working when they search, open a ticket or try to pay, so they cannot book. Because the app is the only route to book in many cases, these failures push customers to abandon the booking and are a likely reason they do not return within 90 days.  
Closes codes: ['app_or_booking_friction', 'support_unreachable_or_chat_loop', 'price_perceived_high'] · nodes ['N2', 'N6', 'N7'] · code mix {"app_or_booking_friction": 76, "pro_behaviour_or_punctuality": 25, "price_perceived_high": 19, "support_or_refund_pain": 19, "support_unreachable_or_chat_loop": 15, "slot_or_availability_issue": 11, "other_emergent": 10, "quality_issue": 10}
- `f5a13cc1` (appstore, quote verified): "App will stop working when you search, open a ticket or trying to pay."
- `93f92750` (play, quote verified): "this app stops working or says temporarily unavailable"
- `1e30947a` (play, quote verified): "the problem is the app. Just doesn't work."
- `2ed790e1` (play, quote verified): "always hangs. this app is not working for me"
- `ba891443` (youtube, quote verified): "There is no phone number, you have to book from app"

### A06 No reachable human customer care number or helpline
Customers say they cannot find a customer care number, call the helpline without anyone answering, or get only automated or AI replies when they want a human. Without a way to reach a person, they cannot resolve grievances, which makes them less likely to trust UC and book again within 90 days.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain'] · nodes ['N2'] · code mix {"support_unreachable_or_chat_loop": 93, "pro_behaviour_or_punctuality": 29, "support_or_refund_pain": 29, "app_or_booking_friction": 27, "quality_issue": 19, "post_service_failure_or_after_sales": 16, "price_perceived_high": 10, "slot_or_availability_issue": 9}
- `04acee2c` (appstore, quote verified): "Customer care support not available. Even no customer care contact number. AI reply only."
- `308ef858` (appstore, quote verified): "Zero support from customer care.Very sad to see no cuatomer care number to get connect."
- `754a1724` (play, quote verified): "there is no customer care number where I can talk to a human"
- `f181389d` (appstore, quote verified): "There is no customer support that we can call."
- `18c111ce` (trustpilot, quote verified): "customer care helpline is horrible.nobody cares.trying to call since last night."

### A07 Professional no-show or very late arrival ⚠ play 83%
Customers say the assigned professional never arrived, arrived hours late, or went silent without notice, so the booked slot was wasted. A missed or late visit with no warning makes people doubt the platform's reliability and is a strong reason not to rebook.  
Closes codes: ['pro_behaviour_or_punctuality', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 88, "support_or_refund_pain": 28, "support_unreachable_or_chat_loop": 24, "app_or_booking_friction": 17, "price_perceived_high": 11, "quality_issue": 8, "slot_or_availability_issue": 5, "other_emergent": 4}
- `112832d6` (appstore, quote verified): "the professional scheduled for the third day never showed up"
- `a1660619` (appstore, quote verified): "On the scheduled day, nobody arrived."
- `c8b0f4db` (play, quote verified): "the professional didn't turn up nor informed unless I called to enquire her arrival time"
- `8b11550b` (play, quote verified): "the service provider did not come at selected time he was late"
- `fda79dec` (play, quote verified): "professional never arrived and no prior communication. kept delaying until i cancelled"

### A08 Fix fails soon after visit; warranty ends
Customers say the repair or service failed within days or months, and the problem came back once the warranty period ran out. Some report that support then refused help or went silent, so they lost trust in UC for that category and were unlikely to rebook.  
Closes codes: ['post_service_failure_or_after_sales', 'support_or_refund_pain', 'quality_issue'] · nodes ['N2'] · code mix {"post_service_failure_or_after_sales": 49, "quality_issue": 43, "support_or_refund_pain": 29, "pro_behaviour_or_punctuality": 15, "price_perceived_high": 11, "damage_or_safety": 9, "support_unreachable_or_chat_loop": 8, "app_or_booking_friction": 4}
- `2a3f8761` (appstore, quote verified): "My refrigerator leakage issue returned within 7 days, but customer support refused to help because the warranty had expired by just a few hours."
- `82e4ced7` (play, quote verified): "warranty given on ac servicing was of 30 days and the issue reoccurred"
- `2ab7da3f` (play, quote verified): "issue reappears next day after their 10 day warranty ends"
- `81b17d4e` (youtube, quote verified): "It stopped working in 5 days and even after 20 days there is no solution."
- `635277a8` (reddit, quote verified): "right after the day the warranty period ended , the AC started leaking , and now Urban Company arent responding to any complaints/emails"

### A09 Refunds delayed, partial or never issued after cancellation
Customers say their money was deducted or only partly refunded after a cancelled or unfinished booking, and some never received anything back. Refund disputes like these erode trust and make customers unlikely to book again within 90 days.  
Closes codes: ['support_or_refund_pain', 'quality_issue'] · nodes ['N2'] · code mix {"support_or_refund_pain": 51, "pro_behaviour_or_punctuality": 22, "app_or_booking_friction": 18, "quality_issue": 13, "support_unreachable_or_chat_loop": 13, "price_perceived_high": 11, "other_emergent": 10, "damage_or_safety": 4}
- `6eb3cd26` (appstore, quote verified): "Company cancelled my service I paid 150 rs and refunded only 50 rs"
- `73e7836a` (appstore, quote verified): "They deducted our money and not refunded full amount."
- `46477ac8` (play, quote verified): "there is no refund after making the payment"
- `96506a02` (play, quote verified): "there is no proper refund procedure. I paid for a job but they didn't come for that work and I haven't got refund for it"
- `07306596` (appstore, quote verified): "Urban Company has not refunded the advance amount I paid!"

### A10 Service not offered in customer's area or city
Customers find that Urban Company does not serve their locality or city, so they cannot book even when they want to. Because the need goes unmet at the point of search, they cannot rebook and are likely to turn to another provider.  
Closes codes: ['service_not_available_in_city'] · nodes ['N1', 'N7'] · code mix {"service_not_available_in_city": 29, "pro_behaviour_or_punctuality": 18, "support_unreachable_or_chat_loop": 12, "app_or_booking_friction": 9, "quality_issue": 7, "support_or_refund_pain": 7, "price_perceived_high": 6, "other_emergent": 5}
- `b2fdc8da` (play, quote verified): "no service available in my area which is urban"
- `5ee1f5b0` (play, quote verified): "it says service is not available in my area"
- `f464a1f5` (play, quote verified): "not serviceable in your area"
- `46b1f147` (youtube, quote verified): "but its not available, maybe its only available in metropolitan cities"
- `349879ec` (youtube, quote verified): "this service only in Hyd or other citys"

### A11 Unneeded AC gas top-ups and quick post-service failure ⚠ play 81%
Customers say pros pushed gas refilling on AC units that were new or did not need it, and the AC failed again within weeks or months, sometimes after installation or cleaning damage. This makes them feel overcharged and distrustful, so they are unlikely to rebook UC for AC work.  
Closes codes: ['post_service_failure_or_after_sales', 'pro_behaviour_or_punctuality', 'price_perceived_high', 'quality_issue'] · nodes ['N2', 'N6'] · code mix {"quality_issue": 38, "post_service_failure_or_after_sales": 29, "pro_behaviour_or_punctuality": 24, "price_perceived_high": 15, "support_or_refund_pain": 13, "support_unreachable_or_chat_loop": 12, "damage_or_safety": 11, "diy": 3}
- `8554f250` (play, quote verified): "Due to improper installation by the technician, my AC became faulty shortly after service."
- `ac4eb006` (play, quote verified): "they forcibly asked me to fill gas in my ac even though I had a new one ac"
- `4c1eaadb` (play, quote verified): "tried to fleece money citing gas issue in the AC whereas the AC is new one"
- `6fe2780f` (play, quote verified): "Their gas refilling in AC doesn't even last 2 months even after their technician fixes all the "leakages" before gas charging."
- `a64ff9ea` (youtube, quote verified): "They will cheat you by unnesserly filling AC gas. Which is not required."

### A12 Technician no-show, late arrival or early exit
Customers say the technician never came, arrived hours late, or left the job unfinished, and calls to support went unanswered or led nowhere. Because the core service failed to happen or was left incomplete, these customers have little reason to rebook.  
Closes codes: ['pro_behaviour_or_punctuality', 'quality_issue', 'support_unreachable_or_chat_loop', 'support_or_refund_pain'] · nodes ['N2'] · code mix {"pro_behaviour_or_punctuality": 29, "quality_issue": 17, "support_or_refund_pain": 16, "support_unreachable_or_chat_loop": 10, "app_or_booking_friction": 7, "post_service_failure_or_after_sales": 6, "damage_or_safety": 3, "price_perceived_high": 3}
- `1313fccd` (appstore, quote verified): "no technician was available at the scheduled time, and the appointment was eventually cancelled by the technician"
- `b26a84b6` (appstore, quote verified): "The professional left the assigned job incomplete"
- `95449780` (play, quote verified): "the technician left in less than an hour without completing the job properly"
- `9618f8b3` (play, quote verified): "technician are not coming in time"
- `7b12b4e9` (youtube, quote verified): "कोई इंजीनियर मेरे यहाँ नहीं पहुँचा"

### A13 Unprofessional, rude or arrogant professionals
Customers describe professionals who were rude, arrogant, disinterested, argumentative about scope, or untrained, and say they cannot select or trust them. This conduct makes customers unwilling to rebook UC, even when they are not complaining about the finished work.  
Closes codes: ['pro_behaviour_or_punctuality', 'wants_same_or_chosen_professional', 'quality_issue'] · nodes ['N2', 'N6', 'N7'] · code mix {"pro_behaviour_or_punctuality": 29, "quality_issue": 12, "support_or_refund_pain": 10, "app_or_booking_friction": 6, "price_perceived_high": 6, "support_unreachable_or_chat_loop": 6, "slot_or_availability_issue": 5, "other_emergent": 4}
- `a412aa9e` (appstore, quote verified): "In many instances the professional comes and argues what is covered and not covered"
- `02a129e6` (appstore, quote verified): "these guys are really rude and arrogant"
- `7ec1b9f9` (play, quote verified): "the assigned professionals have behaved unprofessionally by calling early in the morning, speaking rudely, refusing to attend the service"
- `0b3bd4a1` (appstore, quote verified): "The professional who arrived at my place seemed disinterested from the beginning."
- `b3a4eb1d` (appstore, quote verified): "Do not rely on these guys for service related requirements!!! They cannot be trusted!!!!"

### A14 Support unresponsive and complaints left unresolved ⚠ play 83%
Customers say calls and chat go unanswered, and that when support does reply, the answers do not address the problem or resolve it. Without a working channel to fix problems, customers lose trust in UC after a bad service and do not rebook.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain', 'post_service_failure_or_after_sales'] · nodes ['N2'] · code mix {"support_unreachable_or_chat_loop": 21, "support_or_refund_pain": 17, "pro_behaviour_or_punctuality": 12, "post_service_failure_or_after_sales": 11, "quality_issue": 11, "app_or_booking_friction": 5, "price_perceived_high": 3, "slot_or_availability_issue": 2}
- `efd967ac` (appstore, quote verified): "instead of repeatedly giving answers that do not even comprehend the problem first"
- `e22bead2` (play, quote verified): "Worst after sales service, no one replies to their support chat."
- `e5efe8f8` (play, quote verified): "despite calling, there is no response."
- `bccc88bf` (play, quote verified): "no one responding, technician and chat."
- `6a64478c` (youtube, quote verified): "They don’t resolve issue’s properly."

### A15 Perceived as a scam or cheating company
Customers describe Urban Company as cheating or scamming them, citing money taken from accounts, unexplained or unnecessary charges, deductions for the pro's mistakes, and theft of customers' belongings. This breaks basic trust, so a customer who feels cheated is very unlikely to book again within 90 days.  
Closes codes: ['damage_or_safety', 'price_perceived_high', 'support_or_refund_pain'] · nodes ['N2', 'N6'] · code mix {"price_perceived_high": 15, "support_or_refund_pain": 14, "damage_or_safety": 13, "other_emergent": 10, "pro_behaviour_or_punctuality": 10, "quality_issue": 6, "app_or_booking_friction": 3, "support_unreachable_or_chat_loop": 3}
- `8cb8a087` (appstore, quote verified): "They are looting people with their services."
- `e5e9fce7` (play, quote verified): "This is a cheating company unnecessary charges. beware of this."
- `a5b1b086` (youtube, quote verified): "Urban Company are scammers."
- `02a67d4b` (appstore, quote verified): "This led to a significant amount of money being stolen from our account."
- `3e5df93c` (youtube, quote verified): "The professional stolen my new charger and even company is supporting her"

### A16 Unexpected extra charges above quoted or estimated price ⚠ play 83%
Customers say the final bill came in well above the estimate, terms, or booking amount, through surge fees, cancellation charges, and extra line items. Because the bill feels unfair and unpredictable, they are unlikely to book again within 90 days.  
Closes codes: ['price_perceived_high', 'support_or_refund_pain', 'small_job_below_minimum'] · nodes ['N2', 'N6', 'N7'] · code mix {"price_perceived_high": 40, "support_or_refund_pain": 8, "pro_behaviour_or_punctuality": 6, "went_to_local_provider": 3, "small_job_below_minimum": 3, "rigid_scope_vs_flexible_local": 3, "app_or_booking_friction": 3, "support_unreachable_or_chat_loop": 2}
- `557bf8fc` (play, quote verified): "only Rs 900 was for service and almost 50% were different charges"
- `ed4b67c4` (play, quote verified): "I was charged 50rs from 164rs booking amount, thats roughly 35%"
- `ad336125` (play, quote verified): "The part that cost 350 rs outside for that he charged 1800 rs."
- `87cef6e1` (play, quote verified): "I was charged ₹1000 more than the estimated cost. This was unexpected and disappointing."
- `56ed23b2` (youtube, quote verified): "i have to pay 2600 rs extra for booster pump but in company terms and conditions it is said 500"

### A17 Cannot reach UC support to resolve issues
Customers say they cannot reach a human at UC, with no customer service line or callback, so problems and refund requests stay unresolved and they want their money back to deal with others. Because the failure is left unresolved with no way to contact the company, customers are unlikely to rebook UC.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain', 'post_service_failure_or_after_sales'] · nodes ['N2'] · code mix {"support_or_refund_pain": 14, "pro_behaviour_or_punctuality": 12, "quality_issue": 11, "post_service_failure_or_after_sales": 9, "support_unreachable_or_chat_loop": 8, "app_or_booking_friction": 7, "other_emergent": 4, "slot_or_availability_issue": 4}
- `ece76610` (play, quote verified): "UC is not helping at all. I am struggling to contact them and get the issue resolved."
- `bf0fde74` (play, quote verified): "there is no way to reach out to UC for help"
- `cd78ed71` (youtube, quote verified): "they will never call UC"
- `bb221309` (appstore, quote verified): "want all my money back so that I can call somebody else not from UC"
- `94ad3d5b` (youtube, quote verified): "UC does not have a customer service support line."

### A18 Unexpected cancellation and inspection fees felt unfair ⚠ play 86%
Customers say they were charged cancellation or inspection fees that were not announced at booking, sometimes after being told cancellation was free, and in some cases with no service delivered. Several also report refunds withheld, so they feel cheated and are unlikely to book again within 90 days.  
Closes codes: ['price_perceived_high', 'support_or_refund_pain', 'app_or_booking_friction'] · nodes ['N2', 'N6', 'N7'] · code mix {"price_perceived_high": 28, "support_or_refund_pain": 22, "pro_behaviour_or_punctuality": 11, "support_unreachable_or_chat_loop": 5, "app_or_booking_friction": 5, "quality_issue": 4, "rigid_scope_vs_flexible_local": 2, "post_service_failure_or_after_sales": 1}
- `2604771c` (play, quote verified): "they said cancellation free and charged me hefty amount after that"
- `4858b07e` (play, quote verified): "I didnot get any refund for the same moreover now I am charged with a cancellation fee"
- `f2954035` (play, quote verified): "they charge the fee if you cancel but no compensation if they do not serve"
- `e149f16b` (play, quote verified): "First they charge, then their technicians doesn't visit, and if we want to cancel, they charge cancellation fee."
- `7d5ea7e9` (appstore, quote verified): "they demand inspection fee which is not announced or mentioned at the time of booking"

### A19 Hit-and-miss quality and limited pro availability
Customers say UC quality is uneven: some services are good, others are hit-and-miss, and pros need better training. They also want more reliable availability of personnel, and a few find prices a little high, though most quotes in this cluster are positive overall. This matters for booking again because inconsistent quality and hard-to-get slots make a repeat booking feel like a gamble.  
Closes codes: ['quality_issue', 'slot_or_availability_issue', 'pro_behaviour_or_punctuality', 'price_perceived_high'] · nodes ['N2', 'N6', 'N7'] · code mix {"pro_behaviour_or_punctuality": 9, "quality_issue": 8, "price_perceived_high": 6, "slot_or_availability_issue": 5, "support_or_refund_pain": 4, "app_or_booking_friction": 3, "went_to_local_provider": 3, "built_own_local_network": 2}
- `c6f1e8e7` (appstore, quote verified): "The service cost is little bit expensive,but the quality of service is ok"
- `a77ea0f9` (play, quote verified): "Provide better training so that customers get better service."
- `221e3e19` (play, quote verified): "Urban company insta help is good, they need to improve availability of their personnel"
- `9a054afa` (play, quote verified): "some services are good and some are hit and miss"

### A20 No slots available when customers try to book ⚠ play 90%
Customers repeatedly find that no slots or professionals are bookable for days or weeks, and some say the app shows slots that cannot be fulfilled. This blocks the next booking, so the customer either waits, gives up or goes elsewhere.  
Closes codes: ['slot_or_availability_issue', 'app_or_booking_friction', 'support_unreachable_or_chat_loop'] · nodes ['N2', 'N7'] · code mix {"slot_or_availability_issue": 28, "app_or_booking_friction": 12, "support_unreachable_or_chat_loop": 5, "pro_behaviour_or_punctuality": 4, "price_perceived_high": 3, "other_emergent": 3, "support_or_refund_pain": 2, "wants_same_or_chosen_professional": 1}
- `78fb794c` (appstore, quote verified): "professionals are rarely available when needed. They are offering slots only after 2 days"
- `6929d629` (appstore, quote verified): "they don’t have professionals who can service. They just display fictional slots in the app"
- `bc5c63ba` (play, quote verified): "no slots available since last 10 days but when i select annual plan for 2 Ac then slots available"
- `cf90d6b2` (play, quote verified): "Slots not available for long period of time."
- `3e158337` (play, quote verified): "everytime I tried booking ... it shows no slots available"

### A21 Unspecified poor service with no concrete reason
Customers say the service is poor, pathetic or disappointing, but give no specific cause such as the work, the professional, support or a price issue. This is a catch-all sentiment that signals dissatisfaction, yet the quotes do not show which fix would bring these customers back within 90 days.  
Closes codes: ['quality_issue', 'support_or_refund_pain', 'pro_behaviour_or_punctuality'] · nodes ['N2'] · code mix {"quality_issue": 18, "support_or_refund_pain": 11, "pro_behaviour_or_punctuality": 8, "other_emergent": 3, "slot_or_availability_issue": 2, "price_perceived_high": 2, "post_service_failure_or_after_sales": 2, "damage_or_safety": 2}
- `e946c178` (appstore, quote verified): "Pathetic Service and Customer Support"
- `6841b633` (play, quote verified): "Extremely poor service."
- `139c0331` (youtube, quote verified): "very bad 👎 rivew about your service"
- `53648025` (appstore, quote verified): "the kind of service received is pathetic"
- `7871c342` (youtube, quote verified): "बहुत ही घटिया सर्विस है भाई तुम्हारी"

### A22 Blanket 'worst service' verdict, mainly on customer care
Customers across all three sources simply call UC's service and customer care the worst they have experienced, with little detail beyond support, after-sales, and occasional bot or leakage mentions. This signals a broad loss of trust in support and after-sales handling, which makes a repeat booking after any problem less likely.  
Closes codes: ['support_or_refund_pain', 'post_service_failure_or_after_sales', 'support_unreachable_or_chat_loop', 'quality_issue'] · nodes ['N2'] · code mix {"support_or_refund_pain": 19, "quality_issue": 10, "pro_behaviour_or_punctuality": 7, "post_service_failure_or_after_sales": 5, "support_unreachable_or_chat_loop": 4, "other_emergent": 3, "app_or_booking_friction": 3}
- `ed42253a` (appstore, quote verified): "The worst customer care that too only bot."
- `c580482a` (play, quote verified): "Worst customer support I ever experienced."
- `7b354604` (play, quote verified): "worst customer support in worst service"
- `9a217b6a` (play, quote verified): "Worst experience with the service and customer care"
- `bfbefe31` (youtube, quote verified): "After sale service is worst"

### A23 Charged upfront or extra without service delivered ⚠ play 85%
Customers say they were asked to pay in advance, charged for a different slot, or asked for more money mid-service, and then received little or no service. Because the charge came before or without the promised work, they feel cheated and are unlikely to book again.  
Closes codes: ['price_perceived_high', 'pro_behaviour_or_punctuality', 'support_or_refund_pain', 'app_or_booking_friction'] · nodes ['N2', 'N6', 'N7'] · code mix {"app_or_booking_friction": 12, "price_perceived_high": 11, "pro_behaviour_or_punctuality": 10, "support_or_refund_pain": 7, "support_unreachable_or_chat_loop": 4, "damage_or_safety": 3, "quality_issue": 3, "slot_or_availability_issue": 2}
- `3ac1793f` (play, quote verified): "sometimes the service providers ask for more money mid service saying that the company will provide the updated bill"
- `8c4b7499` (play, quote verified): "how can you charge for service without providing any service?"
- `23fdc343` (play, quote verified): "they take money in advance and run without any service"
- `eb63d4b2` (play, quote verified): "for a different Slot you charged money , We already Paid for your service"
- `a7dc4753` (appstore, quote verified): "I have been forced to pay for services not rendered."

### A24 Repeated last-minute rescheduling without customer consent
Customers say the service was moved again and again, often at the last minute or automatically, with no alert, no accountability, and no workable new slot, so they kept waiting. Repeated unilateral rescheduling makes UC feel unreliable and wastes the customer's time, which lowers the chance they book again within 90 days.  
Closes codes: ['pro_behaviour_or_punctuality', 'app_or_booking_friction', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 13, "app_or_booking_friction": 8, "quality_issue": 4, "slot_or_availability_issue": 3, "support_unreachable_or_chat_loop": 2, "post_service_failure_or_after_sales": 1, "support_or_refund_pain": 1}
- `322993c7` (appstore, quote verified): "Changed my schedule 3-4 times in a single day, without asking me or getting my permission"
- `1a1e1671` (play, quote verified): "they simply reschedule without even alerting you"
- `147b6dd4` (play, quote verified): "At the last minute they reschedule for next day without prior information to customer"
- `dca2cede` (play, quote verified): "keeps getting rescheduled again and again without any accountability"
- `89db65b8` (play, quote verified): "the professional chosen get rescheduled the timing is automatically changed and we are left waiting"

### A25 Maid cancels or fails to show after booking
Customers say the maid cancelled at the last minute, arrived late, or never came after the booking was confirmed, sometimes with no notice or reason. Repeated no-shows and cancellations leave customers without the service they paid for and make them doubt the next booking will hold.  
Closes codes: ['pro_behaviour_or_punctuality', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 16, "slot_or_availability_issue": 8, "app_or_booking_friction": 5, "support_unreachable_or_chat_loop": 4, "support_or_refund_pain": 3, "other_emergent": 2, "price_perceived_high": 2, "service_not_available_in_city": 1}
- `8e401499` (play, quote verified): "The first instant maid was late then without knowledge they cancelled service."
- `28318112` (play, quote verified): "the maid cancels last minute"
- `e91b3f30` (play, quote verified): "The maid called around 3–3:30 PM and suddenly cancelled the request."
- `82474767` (play, quote verified): "the same maid gets it and she refuses to come"
- `77fc5e7f` (trustpilot, quote verified): "First they show preferred maid later they cancel due to emergency and I faced the trouble"

## Pass B: other_emergent (candidate new codes)

| theme | label | driver group | appstore | play | reddit | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|
| B00 | Generic distrust: calling UC fraud, warning others off | new | 1 | 12 | 0 | 26 | 39 | yes | general_distrust_or_brand_warning | hai, company, ki, customer, urban company, urban |
| B01 | Unhelpful or unreachable customer care, no accountability | experience_failure | 3 | 20 | 0 | 2 | 25 | no |  | customer, care, support, customer care, provide, services |
| B02 | Vague general condemnation and undisclosed terms | new | 3 | 17 | 0 | 4 | 24 | yes | expectation_mismatch_or_undisclosed_terms | service, booking, dont, services, bad, time |
| B03 | Customers call UC a scam or fraud | new | 1 | 11 | 1 | 2 | 15 | yes | scam_or_fraud_perception | fraud company, fraud, company, maids, ads, coupon |
| B04 | Paid money but promised service or benefit not delivered | experience_failure | 1 | 8 | 0 | 3 | 12 | yes | paid_but_promise_not_delivered | cleaning, didnt, coupon, company cancelled, appeared, discount |
| B05 | App glitches and platform complaints in public reviews | fulfilment_failure | 2 | 7 | 0 | 2 | 11 | no |  | app, makes, ads, app shows, number, try |
| B06 | Pro cancellations and intrusive service policies | experience_failure | 1 | 6 | 0 | 2 | 9 | yes | unilateral_cancellation_or_intrusive_policy | cleaning, house, just, help, policies, staff |
| B07 | False billing, extra charges and partner-side grievances | new | 1 | 7 | 0 | 1 | 9 | yes | overbilling_or_partner_exploitation | make, money, working, extra, 30, excuses |

### B00 Generic distrust: calling UC fraud, warning others off
Customers, mostly on YouTube and Play reviews, make broad accusations that UC is a fraud, lies, or only cares about profit. They tell others not to use it, with few concrete details about the service itself. This signals eroded trust and negative word of mouth that rules out rebooking, and the lack of specifics makes the root cause hard to pin down.  
Closes codes: ['other_emergent', 'price_perceived_high', 'pro_behaviour_or_punctuality', 'quality_issue'] · nodes ['N2', 'N6'] · code mix {"other_emergent": 39, "price_perceived_high": 4, "damage_or_safety": 2, "pro_behaviour_or_punctuality": 2, "quality_issue": 1}
- `1c1aa436` (play, quote verified): "company apna fayda dekhti h bas customer or worker ki koi value nhi h"
- `8b90fb3b` (play, quote verified): "company jhut bolti hai"
- `a4d0cf88` (play, quote verified): "chhor company hai isase Koi service mat le"
- `6eb3bca5` (youtube, quote verified): "Mera yah Salah hai ki urban company Se dur raho"
- `bb50947b` (youtube, quote verified): "Please koi v urban company se koi kam mat karana bilkul bekar company hain"

### B01 Unhelpful or unreachable customer care, no accountability
Customers say UC customer care is useless, gives no answers or solutions, and offers no number to call. Some also cite unfulfilled promises such as no replacement pro, no service network for products, and a parcel that never arrived. Together these leave them feeling unsupported, so they vow not to use or recommend UC again.  
Closes codes: ['support_or_refund_pain', 'support_unreachable_or_chat_loop', 'post_service_failure_or_after_sales', 'other_emergent'] · nodes ['N2'] · code mix {"other_emergent": 25, "support_or_refund_pain": 10, "support_unreachable_or_chat_loop": 4, "slot_or_availability_issue": 4, "pro_behaviour_or_punctuality": 3, "post_service_failure_or_after_sales": 3, "quality_issue": 3, "price_perceived_high": 1}
- `0fa93095` (play, quote verified): "UC customer care team is useless in terms of supporting me while I'm not able receive my parcel for water purifier."
- `d4347256` (youtube, quote verified): "They don't provide any number for customer care and are not at all answerable to the customers for any grievances"
- `79a74226` (appstore, quote verified): "Company never bothered to appoint any replacement, leaving me at the mercy of painters and or workers."
- `3012b79d` (appstore, quote verified): "Customer support is painfully unhelpful; unable to give answers, or even solutions."
- `f181389d` (appstore, quote verified): "There is no customer support that we can call."

### B02 Vague general condemnation and undisclosed terms
Customers give blanket negative verdicts such as 'worst service' and 'don't trust', often with no detail on what went wrong. A few point to a mismatch between what was promised at booking (membership, scope, policies) and what was delivered. These reviews signal lost trust and a stated intent not to rebook, but the vague wording makes the root cause hard to pin down.  
Closes codes: ['quality_issue', 'other_emergent', 'app_or_booking_friction', 'price_perceived_high'] · nodes ['N2', 'N6', 'N7'] · code mix {"other_emergent": 24, "support_or_refund_pain": 4, "quality_issue": 3, "price_perceived_high": 2, "damage_or_safety": 2, "pro_behaviour_or_punctuality": 2, "app_or_booking_friction": 2, "post_service_failure_or_after_sales": 1}
- `be4dafa8` (appstore, quote verified): "They have their own unclear policies which they do not disclose at time of booking"
- `3cd3a3d5` (play, quote verified): "Services offered are not as described at the time of booking."
- `2a6e19e0` (play, quote verified): "Deceptive membership and poor service."
- `313384d1` (play, quote verified): "worst service please kindly close the company dont trust urban company service"
- `6f184d95` (play, quote verified): "Next won't prefer for your service"

### B03 Customers call UC a scam or fraud
Customers use blunt fraud and scam language about UC, citing advance payment, ads that don't match what is delivered, fake technicians and fraudulent workers, with little detail on what actually went wrong. This broad loss of trust is why they warn others off and would not book again, and it needs its own code because it fits neither a specific service failure nor a price complaint.  
Closes codes: ['other_emergent', 'damage_or_safety', 'quality_issue', 'price_perceived_high'] · nodes ['N2', 'N6'] · code mix {"other_emergent": 15, "quality_issue": 2, "price_perceived_high": 2, "post_service_failure_or_after_sales": 1, "support_unreachable_or_chat_loop": 1, "app_or_booking_friction": 1, "damage_or_safety": 1}
- `5a377c5a` (play, quote verified): "they also scam you by making you pay in advance for the service"
- `105779fa` (play, quote verified): "They have fake technicians"
- `f058fbeb` (play, quote verified): "fraud company and fraudster workers"
- `57477d53` (play, quote verified): "they advertise something and u get something"
- `a5b1b086` (youtube, quote verified): "Urban Company are scammers."

### B04 Paid money but promised service or benefit not delivered
Customers report being charged for cancelled or skipped jobs, getting partial refunds, or not receiving what was promised, such as membership discounts, coupons or included scope. These money-for-nothing experiences break trust in UC's pricing and promises, so customers are unwilling to rebook.  
Closes codes: ['support_or_refund_pain', 'quality_issue', 'price_perceived_high', 'app_or_booking_friction'] · nodes ['N2', 'N6', 'N7'] · code mix {"other_emergent": 12, "support_or_refund_pain": 4, "quality_issue": 3, "price_perceived_high": 3, "app_or_booking_friction": 3}
- `6eb3cd26` (appstore, quote verified): "Company cancelled my service I paid 150 rs and refunded only 50 rs"
- `ed2a9c02` (play, quote verified): "The service amount was refunded, but the 6-month subscription was not."
- `d626bdf6` (play, quote verified): "While booking, it appeared that chimney cleaning was included, but later I was informed that it was not."
- `15412533` (play, quote verified): "I paid for the annual membership and didn't even get a discount on a plumbing job."
- `63c5d373` (play, quote verified): "i lost 1000.00 rupees without any service they charged"

### B05 App glitches and platform complaints in public reviews
Mostly app-store and Play reviews about the app itself. They report unexpected OTPs, the app freezing on location, slots showing as unavailable after one service, upfront booking amounts, and no way to reach support. Some reviewers say they now use competing apps, so app friction here pushes customers to rebook elsewhere.  
Closes codes: ['app_or_booking_friction', 'support_unreachable_or_chat_loop', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"other_emergent": 11, "app_or_booking_friction": 2, "slot_or_availability_issue": 1, "post_service_failure_or_after_sales": 1, "quality_issue": 1, "support_unreachable_or_chat_loop": 1, "price_perceived_high": 1}
- `67ec05f5` (play, quote verified): "I'm getting OTP. Without any attempt of Login in this UrbanClap App."
- `f46a909f` (play, quote verified): "after one service only the app shows as slots are not available"
- `afdbc790` (play, quote verified): "App gets stuck at getting my location and then no response"
- `63c08ebd` (youtube, quote verified): "यह ऐप कस्टमर से बुकिंग अमाउंट पहले ले लेते हैं"
- `8ae65f99` (appstore, quote verified): "Since there’s no option or way to get support from them, I have decided to rate them in AppStore."

### B06 Pro cancellations and intrusive service policies
Customers describe cancellations with no notice, including one over a 4.5* instead of 5* rating, and policies they find intrusive or rigid, such as photos taken without permission and a machine reading required before service. These erode trust and make customers reluctant to rebook; a few off-theme quotes (Rentokil AMC, 24-hour help query) are noise.  
Closes codes: ['pro_behaviour_or_punctuality', 'damage_or_safety', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"other_emergent": 9, "pro_behaviour_or_punctuality": 2, "slot_or_availability_issue": 1, "quality_issue": 1}
- `e74e25eb` (play, quote verified): "Your policies of taking photos of the house without my permission"
- `cf3c80c7` (play, quote verified): "cancellations are done without prior notice just before the job is yet to start"
- `92837e3e` (play, quote verified): "the AC cleaning and service will not proceed until the Copilot machine gives a reading"
- `8316af44` (play, quote verified): "Cleaning staff just visited home and cancel the scheduled service for giving 4.5* rating for previous cleaning session instead of 5*."

### B07 False billing, extra charges and partner-side grievances
Quotes describe professionals padding bills, inflating item prices or demanding extra money, alongside partner complaints about 30% commission, penalties and heavy workloads. Customers who feel overcharged or misled lose trust, and the partner-side complaints may point to service quality and supply problems.  
Closes codes: ['price_perceived_high', 'pro_behaviour_or_punctuality', 'quality_issue'] · nodes ['N2', 'N6'] · code mix {"other_emergent": 9, "price_perceived_high": 4, "quality_issue": 2, "pro_behaviour_or_punctuality": 2, "support_or_refund_pain": 2, "support_unreachable_or_chat_loop": 1, "language_or_communication_mismatch": 1}
- `f2529385` (appstore, quote verified): "the carpenters come and make excuses to get extra money, and cancel the job if they can’t get the money"
- `58b76254` (play, quote verified): "They repeat this often and make us pay the penalty stating it will unfair to the replacement."
- `457aa838` (play, quote verified): "giving false bills and harsh working hours for there partners"
- `e9518492` (play, quote verified): "And it also takes 30% commission."
- `158813ec` (play, quote verified): "billing clients at double the rate while misrepresenting them as genuine company-supplied items"

## Pass C: nothing_went_wrong

| theme | label | driver group | appstore | play | reddit | trustpilot | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C00 | Missing single-bathroom/kitchen cleaning options; DIY cleaning tips | nothing_went_wrong | 2 | 27 | 1 | 0 | 41 | 71 | no |  | cleaning, clean, water, option, bathroom, filter |
| C01 | Rigid service scope and no say in who comes | nothing_went_wrong | 13 | 28 | 3 | 2 | 5 | 51 | no |  | service, app, booking, use, help, uc |
| C02 ⚠ | Do it themselves or skip professional servicing | nothing_went_wrong | 1 | 6 | 0 | 0 | 30 | 37 | no |  | hai, se, kar, ki, ke, hi |
| C03 ⚠ | UC costs more than local providers, especially small jobs | price | 2 | 26 | 1 | 0 | 2 | 31 | no |  | local, high, charge, services, minimum, electrician |
| C04 | Local vendors and maids seen as cheaper, more flexible | nothing_went_wrong | 1 | 8 | 7 | 0 | 4 | 20 | no |  | urban, company, local, work, urban company, better |
| C05 ⚠ | Self-service AC and grooming instead of hiring | nothing_went_wrong | 0 | 0 | 0 | 0 | 13 | 13 | no |  | hai, se, ne, hu, baar, har |
| C06 | Cannot choose pro; language and access barriers | nothing_went_wrong | 2 | 7 | 0 | 0 | 0 | 9 | no |  | hindi, customers, understand, professional, select, professionals |

### C00 Missing single-bathroom/kitchen cleaning options; DIY cleaning tips
Customers complain that UC removed or lacks small, single-room cleaning options (one bathroom, kitchen), which they would use when the maid is on leave. Many other members are YouTube commenters sharing DIY cleaning and AC/filter tips, so they handle cleaning themselves and the UC scope gap blocks rebooking for small jobs.  
Closes codes: ['rigid_scope_vs_flexible_local', 'diy', 'small_job_below_minimum'] · nodes ['N6', 'N7'] · code mix {"diy": 39, "rigid_scope_vs_flexible_local": 19, "price_perceived_high": 10, "quality_issue": 7, "pro_behaviour_or_punctuality": 6, "went_to_local_provider": 5, "support_or_refund_pain": 3, "small_job_below_minimum": 2}
- `946501da` (appstore, quote verified): "You’ll have removed Single Bathroom cleaning option from the app which is leaving me helpless"
- `a2e196a6` (play, quote verified): "then you guys removed the cleaning options for both the kitchen and the washroom??"
- `cc006291` (play, quote verified): "just add one more option simple bathroom cleaning which we can avail when customers maid is on leave"
- `d3e69f13` (play, quote verified): "there is no option for 1 bathroom cleaning"
- `a78c17f6` (youtube, quote verified): "Works better if you clean from the inside out and rinse 1 time, spray on coil cleaner"

### C01 Rigid service scope and no say in who comes
Customers say UC refuses or limits jobs as 'not covered' (an unsupported purifier, stickers on cabinets) and gives them no choice of professional or control over the booking. This leaves them stuck when needs fall outside the fixed scope, so they turn to flexible local providers.  
Closes codes: ['rigid_scope_vs_flexible_local', 'wants_same_or_chosen_professional', 'app_or_booking_friction'] · nodes ['N6', 'N7'] · code mix {"rigid_scope_vs_flexible_local": 20, "pro_behaviour_or_punctuality": 20, "price_perceived_high": 15, "went_to_local_provider": 14, "support_or_refund_pain": 13, "quality_issue": 10, "app_or_booking_friction": 10, "wants_same_or_chosen_professional": 7}
- `52cdeeee` (play, quote verified): "technician came he denied service stating we do not deal with this purifier and don't have any spare of this"
- `d6249359` (play, quote verified): "has said this is not covered in booked service."
- `3b7b2002` (play, quote verified): "good service professional is not showing in app for booking even if she is free and no booking"
- `61921b66` (youtube, quote verified): "you denied the service because the kitchen cabinets had some stickers"
- `32adace7` (trustpilot, quote verified): "We are not even allowed to choose whom we want they shld atleast give us few options"

### C02 Do it themselves or skip professional servicing ⚠ youtube 81%
Mostly YouTube commenters say they clean or service things themselves (home cleaning, opening up the AC), or have gone years without servicing and had no problems. Others only just learned UC offers AC service, or say a local option is easy to find. They see no need to hire UC, so they don't rebook.  
Closes codes: ['diy', 'unaware_uc_offers_that_category', 'need_is_infrequent_or_seasonal', 'went_to_local_provider'] · nodes ['N3', 'N5', 'N6'] · code mix {"diy": 19, "contacted_same_pro_directly": 4, "quality_issue": 4, "went_to_local_provider": 4, "rigid_scope_vs_flexible_local": 3, "pro_behaviour_or_punctuality": 3, "price_perceived_high": 2, "need_is_infrequent_or_seasonal": 2}
- `cd03ca67` (youtube, quote verified): "waha mil jayenge koi se bhi a ke ho bs size milalena"
- `8f6588fb` (youtube, quote verified): "Mujhe Aaj pata chala ac service bhi hoti hai 8 sal ho Gaye leke"
- `75340c7a` (youtube, quote verified): "Mera 4 sal se nahi hua hai koi pareshani to nahi hogi"
- `a11df7e6` (youtube, quote verified): "mene bhi kal hi kholke service Kari hai"
- `65a82170` (youtube, quote verified): "apne gar ki sfai khud krte h chotu"

### C03 UC costs more than local providers, especially small jobs ⚠ play 84%
Customers say UC charges, visit fees and extra slot or peak-hour fees are higher than local repairers, society helpers or doing the job themselves. The gap feels worst on small jobs like electrician work, so they turn to cheaper local options instead of rebooking.  
Closes codes: ['price_perceived_high', 'went_to_local_provider', 'small_job_below_minimum'] · nodes ['N6', 'N7'] · code mix {"price_perceived_high": 29, "went_to_local_provider": 12, "small_job_below_minimum": 9, "rigid_scope_vs_flexible_local": 5, "quality_issue": 4, "diy": 2, "language_or_communication_mismatch": 2, "support_or_refund_pain": 2}
- `ce868be2` (play, quote verified): "these people are charging 100rs extra for basic time slots i.e 9AM to 6PM"
- `0afaca98` (play, quote verified): "charges are so much high. More than local service"
- `99ba97bf` (play, quote verified): "they take too much fees on small services too making it costly"
- `2a102005` (play, quote verified): "I feel it's a bit expensive for small electrician work."
- `bc1e1760` (reddit, quote verified): "on average they cost twice for few services I was looking for compared to my local society guy"

### C04 Local vendors and maids seen as cheaper, more flexible
Customers recommend or choose local plumbers, electricians, shop-sourced contacts and their own maid over UC. They see them as cheaper, more flexible on extra work and often better, while UC is seen as rigidly scoped and costly. This pulls customers away from rebooking UC even when nothing specific went wrong.  
Closes codes: ['went_to_local_provider', 'built_own_local_network', 'has_regular_help_or_own_vendor', 'rigid_scope_vs_flexible_local'] · nodes ['N5', 'N6'] · code mix {"price_perceived_high": 6, "quality_issue": 5, "went_to_local_provider": 5, "built_own_local_network": 4, "pro_behaviour_or_punctuality": 3, "has_regular_help_or_own_vendor": 3, "category_narrowing": 3, "rigid_scope_vs_flexible_local": 2}
- `dd9505a5` (play, quote verified): "local plumber and electrician can do the job better"
- `fd60c5de` (play, quote verified): "rather opt for local vendors than high cost of this"
- `d2144b27` (youtube, quote verified): "Please pay extra to your house maid and they will do much better than urban company"
- `dfbe5cee` (reddit, quote verified): "Get contacts from local stores that sell electronics, plumbing, painting supplies etc."
- `dbdf499e` (reddit, quote verified): "local guys are flexible like they will clean some extra sides but urban company will be just professional"

### C05 Self-service AC and grooming instead of hiring ⚠ youtube 100%
Commenters across several languages talk about cleaning AC filters, washing, threading or fixing things themselves, and ask for DIY instructions such as how to wash, whether the AC must be off, or how to reset parts. They treat these as routine tasks to handle at home on a regular cycle, so there is no need to book UC again.  
Closes codes: ['diy', 'need_is_infrequent_or_seasonal', 'small_job_below_minimum'] · nodes ['N3', 'N6', 'N7'] · code mix {"diy": 11, "need_is_infrequent_or_seasonal": 1, "contacted_same_pro_directly": 1}
- `c0da5c57` (youtube, quote verified): "ac band karke saaf karne chaiye ya ac on me he kar sakte hai"
- `59018bd1` (youtube, quote verified): "Fr kese saf Krna h pani se dhoke?"
- `099b2b95` (youtube, quote verified): "வாரத்தில் மூன்றுநாள் கழுவிடுவேன்."
- `77ab06d6` (youtube, quote verified): "main har 10 din par khud se threding karti hu"
- `36dcadf9` (youtube, quote verified): "ઘરે જ સર્વિસ કરી નાખું છું"

### C06 Cannot choose pro; language and access barriers
Customers say they cannot select or re-select a professional (including by religion or a trusted pro), and that Hindi-only pros or executives, or phone-only contact, leave them unable to communicate. Slots and the same pro are rarely available, so they hold off on rebooking or move to alternatives like Snabbit.  
Closes codes: ['wants_same_or_chosen_professional', 'language_or_communication_mismatch', 'slot_or_availability_issue', 'rigid_scope_vs_flexible_local'] · nodes ['N2', 'N6', 'N7'] · code mix {"wants_same_or_chosen_professional": 4, "slot_or_availability_issue": 3, "language_or_communication_mismatch": 3, "pro_behaviour_or_punctuality": 3, "rigid_scope_vs_flexible_local": 1, "went_to_local_provider": 1, "other_emergent": 1, "quality_issue": 1}
- `2298b814` (appstore, quote verified): "The executives who contact customers speak only Hindi, making communication difficult for customers who do not understand the language."
- `a0e06061` (play, quote verified): "I'll not book unless I get my reliable professional."
- `76ebc9ed` (play, quote verified): "he only speaks hindi. the assigned work was also not done, because i couldn't understand what he said"
- `2d7804de` (play, quote verified): "Since I am Deaf, I cannot communicate through phone calls."
- `beb641e3` (play, quote verified): "professionals are unprofessional and we are not allowed to select the professionals"
