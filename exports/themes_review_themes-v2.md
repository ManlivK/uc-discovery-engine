# Milestone 5 theme review (themes-v2)

Clustered locally on each item's English labelling rationale; quotes shown are the customers' verbatim, verified words. Counts are labelled items in each pass; **label sample sizes** per source: appstore 429, play 2,500, reddit 58, trustpilot 14, youtube 905 (Play is a 2,500-item sample of 4,930). ⚠ = one source is more than 80% of a theme's members.

## Pass A: Reasons (failure, fulfilment, price and other non-repeat signals)

| theme | label | driver group | appstore | play | reddit | trustpilot | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2:A00 ⚠ | Last-minute cancellations and reschedules leave bookings unfulfilled | fulfilment_failure | 139 | 807 | 2 | 4 | 25 | 977 | no |  | reviewer, service, app, booking, instahelp, customer |
| v2:A01 | Water purifier fails after service; support unreachable | experience_failure | 21 | 79 | 0 | 2 | 150 | 252 | no |  | purifier, water, native, water purifier, buy, commenter |
| v2:A02 | AC fix fails soon after UC visit | experience_failure | 22 | 129 | 2 | 1 | 35 | 189 | no |  | ac, gas, ac service, customer, uc, warranty |
| v2:A03 | Deep and bathroom cleaning done partially, wrongly or not at all | experience_failure | 31 | 118 | 6 | 2 | 23 | 180 | no |  | cleaning, bathroom, bathroom cleaning, kitchen, deep, customer |
| v2:A04 ⚠ | UC cancels bookings at the last minute without notice | fulfilment_failure | 14 | 72 | 0 | 0 | 2 | 88 | no |  | uc, cancelled, uc cancelled, booking, bookings, says |
| v2:A05 ⚠ | Viewers self-cleaning AC filters and coils at home | nothing_went_wrong | 0 | 2 | 1 | 0 | 80 | 83 | no |  | video, diy, experience, viewer, cleaning, uc experience |
| v2:A06 | Price and fees felt too high versus alternatives | price | 9 | 59 | 2 | 0 | 6 | 76 | no |  | prices, ucs, high, finds ucs, charges, finds |
| v2:A07 | UC seen as a fraud or cheating company | experience_failure | 6 | 44 | 3 | 0 | 17 | 70 | no |  | calls uc, uc, fraud, calls, otheremergent, reviewer |
| v2:A08 | Painting jobs refused, unfinished or poorly finished | experience_failure | 8 | 24 | 0 | 0 | 9 | 41 | no |  | painting, carpenter, job, paint, work, text |
| v2:A09 ⚠ | Maid bookings cancelled or rescheduled at short notice | fulfilment_failure | 1 | 32 | 1 | 1 | 2 | 37 | no |  | maid, instahelp maid, instahelp, booking, cancelled, maids |
| v2:A10 | Repairs failed; support unresponsive or refuses refund | experience_failure | 8 | 24 | 5 | 0 | 0 | 37 | no |  | washing machine, machine, washing, repair, technician, uc |
| v2:A11 | Salon visits incomplete, late or unrefunded after payment | experience_failure | 7 | 22 | 0 | 1 | 3 | 33 | no |  | salon, massage, haircut, womens, gender, mens |
| v2:A12 ⚠ | Vague 'worst service' verdicts, mostly about poor customer care | experience_failure | 3 | 28 | 0 | 0 | 2 | 33 | no |  | worst, service, reviewer calls, ucs, calls, calls ucs |
| v2:A13 ⚠ | Cannot reach UC support or professional through app | experience_failure | 4 | 26 | 0 | 0 | 2 | 32 | no |  | uc, app, reviewer, says, uc does, reach uc |
| v2:A14 ⚠ | Repair failed to fix fault and problem recurred | experience_failure | 4 | 24 | 0 | 0 | 0 | 28 | no |  | plumber, failed, repair, technician, customer, fridge |
| v2:A15 | Service not offered in customer's city or area | fulfilment_failure | 2 | 20 | 2 | 0 | 3 | 27 | no |  | uc, asks uc, asks, cities, add, praises |
| v2:A16 | Complaints ignored by unresponsive support and bots | experience_failure | 3 | 17 | 0 | 0 | 2 | 22 | no |  | uc, partners, service, otheremergent, says uc, reviewer |
| v2:A17 | Maids work slowly, poorly or are untrained | experience_failure | 4 | 9 | 0 | 0 | 7 | 20 | no |  | maid, uc instahelp, maids, uc, instahelp, describes |

### v2:A00 Last-minute cancellations and reschedules leave bookings unfulfilled ⚠ play 83%
Customers say UC or the professional cancelled, rescheduled or never showed up, often within minutes or 30 minutes of the slot, and no slot was offered in its place. When support could not be reached to fix it, the customer lost trust and is unlikely to book again within 90 days.  
Closes codes: ['last_minute_cancel_or_reschedule_without_notice', 'pro_behaviour_or_punctuality', 'support_unreachable_or_chat_loop', 'distrust_or_scam_perception'] · nodes ['N2', 'N5', 'N6', 'N7'] · code mix {"pro_behaviour_or_punctuality": 389, "app_or_booking_friction": 304, "support_unreachable_or_chat_loop": 276, "support_or_refund_pain": 236, "price_perceived_high": 233, "slot_or_availability_issue": 117, "quality_issue": 114, "other_emergent": 36}
- `478f1e36` (appstore, quote verified): "right after the call he cancelled the booking it just took 1 min not good at all"
- `d5e306e2` (appstore, quote verified): "professional refused to come also abruptly they have cut the call"
- `b3019e68` (play, quote verified): "whenever user books the service in advance expert never arrived either it get cancelled or rescheduled"
- `7cd36b49` (play, quote verified): "Once the worker called me 30mins before the booking and told they can't come"
- `2515a62b` (trustpilot, quote verified): "This is a company that cancel the very last minute and leave you in the ditch."

### v2:A01 Water purifier fails after service; support unreachable
Customers say the purifier broke again or stopped dispensing water after a UC visit, and that follow-up complaints go unanswered because customer care and support chat do not respond. Because the fix did not hold and no one helped resolve it, these customers are unlikely to book UC again.  
Closes codes: ['post_service_failure_or_after_sales', 'support_unreachable_or_chat_loop', 'support_or_refund_pain'] · nodes ['N2'] · code mix {"post_service_failure_or_after_sales": 125, "quality_issue": 91, "support_or_refund_pain": 65, "support_unreachable_or_chat_loop": 57, "pro_behaviour_or_punctuality": 51, "price_perceived_high": 28, "other_emergent": 25, "app_or_booking_friction": 17}
- `e22bead2` (play, quote verified): "Worst after sales service, no one replies to their support chat."
- `d94afeea` (play, quote verified): "customer care ko call karte h to koi help nhi hoti"
- `4cde6c77` (youtube, quote verified): "it suddenly stopped water dispensing"
- `c0f9b1b0` (trustpilot, quote verified): "after service the glass tray become stukked no service person came still now after complaint raised"
- `18c111ce` (trustpilot, quote verified): "customer care helpline is horrible.nobody cares.trying to call since last night."

### v2:A02 AC fix fails soon after UC visit
Customers say their AC stopped cooling, leaked or stayed broken within days or weeks of a UC service, repair or gas refill, and some say they paid without the problem being resolved. Because the repair did not hold, these customers are unlikely to book UC again for AC work, even though the same cluster also contains no-shows, rude professionals and damage.  
Closes codes: ['post_service_failure_or_after_sales', 'quality_issue', 'paid_but_not_delivered', 'support_unreachable_or_chat_loop'] · nodes ['N2'] · code mix {"quality_issue": 104, "pro_behaviour_or_punctuality": 78, "post_service_failure_or_after_sales": 67, "support_or_refund_pain": 56, "price_perceived_high": 55, "damage_or_safety": 39, "support_unreachable_or_chat_loop": 31, "app_or_booking_friction": 14}
- `e423236d` (play, quote verified): "even after that AC is not working fine"
- `5fc2dbad` (play, quote verified): "the quality of gas refilling was so cheap that it destroyed my ac"
- `144d808f` (youtube, quote verified): "It worked for 4 days and has now stopped cooling."
- `635277a8` (reddit, quote verified): "right after the day the warranty period ended , the AC started leaking , and now Urban Company arent responding to any complaints/emails"
- `6f550788` (trustpilot, quote verified): "We paid rs 2500 but the ac issue remained unresolved."

### v2:A03 Deep and bathroom cleaning done partially, wrongly or not at all
Customers say the deep or bathroom clean was skipped, cut to a fraction of what was paid for, or done with the wrong method, and some were pushed to pay for more. Because the paid job did not match what was delivered, these customers are unlikely to rebook for cleaning.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'damage_or_safety', 'support_or_refund_pain'] · nodes ['N2'] · code mix {"pro_behaviour_or_punctuality": 81, "quality_issue": 66, "support_or_refund_pain": 50, "price_perceived_high": 33, "damage_or_safety": 29, "rigid_scope_vs_flexible_local": 25, "app_or_booking_friction": 20, "support_unreachable_or_chat_loop": 19}
- `610e9063` (play, quote verified): "Took 4000 for room clean but room was only cleaned like 10%"
- `4fd861a0` (play, quote verified): "The lady just can't clean properly. She is not capable."
- `349dde37` (youtube, quote verified): "he washed by broom only, he told me no machine cleaning, that is only to show on video"
- `ea0a875f` (youtube, quote verified): "The Urban Company didn't clean my Bathroom. I have the video."
- `77f8987e` (trustpilot, quote verified): "He applied incorrect chemical on all faucets and chrome plates that damaged the polish of my Geberit and Grohe branded bathroom fittings."

### v2:A04 UC cancels bookings at the last minute without notice ⚠ play 82%
Customers say UC or its professionals cancel confirmed bookings minutes before the appointment, sometimes without any notice, and in some cases the customer is still charged or not refunded in full. This makes customers stop relying on UC, so they are unlikely to book again within 90 days.  
Closes codes: ['last_minute_cancel_or_reschedule_without_notice', 'paid_but_not_delivered', 'slot_or_availability_issue', 'distrust_or_scam_perception'] · nodes ['N2', 'N5', 'N6', 'N7'] · code mix {"pro_behaviour_or_punctuality": 58, "app_or_booking_friction": 28, "support_or_refund_pain": 22, "slot_or_availability_issue": 20, "support_unreachable_or_chat_loop": 13, "price_perceived_high": 12, "other_emergent": 7, "quality_issue": 4}
- `e0d3c7ea` (appstore, quote verified): "They book it and cancel at last minute- do not rely on this urban company"
- `c2241438` (play, quote verified): "they cancelled my booking automatically from their without any intimation"
- `2d698484` (play, quote verified): "Everytime they cancel the booking at end moment from their side without providing any compensation."
- `cdb90191` (play, quote verified): "has so much of authority to cancel the bookings 3 times just 2-3 minutes before the appointment time"
- `e3b717c9` (youtube, quote verified): "always cancel in last moment"

### v2:A05 Viewers self-cleaning AC filters and coils at home ⚠ youtube 96%
Viewers of an AC cleaning video ask whether they can clean the filter and coils themselves with a vacuum, water or a DIY solution instead of booking a service. Because they plan to handle the job alone, they have no reason to book UC again for this need.  
Closes codes: ['diy'] · nodes ['N6'] · code mix {"diy": 68, "price_perceived_high": 6, "service_not_available_in_city": 5, "quality_issue": 4, "need_is_infrequent_or_seasonal": 1, "pro_behaviour_or_punctuality": 1, "built_own_local_network": 1, "support_unreachable_or_chat_loop": 1}
- `0b268b35` (youtube, quote verified): "What about removing the filter and washing it?"
- `5af7d542` (youtube, quote verified): "high pressure water can easily collapse the thin and fragile coil cooler fins"
- `8037f019` (youtube, quote verified): "Vaccum cleaner se dhul nahi nikalte hai kya"
- `04195a40` (youtube, quote verified): "New AC Me Self Vaccum se koi problem nhi hoti"
- `dbff98ab` (youtube, quote verified): "I used a DIY solution of water, white vinegar, and a few drops of dish soap in that spray bottle!"

### v2:A06 Price and fees felt too high versus alternatives
Customers say UC's prices, consultation fees, cancellation charges and rising rates feel too high, and some find the same services cost about twice as much as a local provider or a rival app. This matters for booking again because perceived overcharging pushes customers toward cheaper local providers or other apps instead of rebooking.  
Closes codes: ['price_perceived_high', 'went_to_local_provider'] · nodes ['N6'] · code mix {"price_perceived_high": 73, "quality_issue": 8, "went_to_local_provider": 8, "pro_behaviour_or_punctuality": 7, "support_or_refund_pain": 4, "app_or_booking_friction": 3, "rigid_scope_vs_flexible_local": 1, "support_unreachable_or_chat_loop": 1}
- `d599f235` (appstore, quote verified): "Price is very high compared to other app"
- `6d58189c` (appstore, quote verified): "UC is charging consultation fees"
- `1061cc8b` (play, quote verified): "service of the company is good but they have increased their charges very high"
- `b0cd7733` (play, quote verified): "Too much overhead costs with confusing actual cost"
- `bc1e1760` (reddit, quote verified): "on average they cost twice for few services I was looking for compared to my local society guy"

### v2:A07 UC seen as a fraud or cheating company
Customers call UC a scam, fraud or cheating company, citing unnecessary charges, refusal to refund money, and workers they see as fraudsters. Once a customer believes the company is dishonest, they are unlikely to book again and may warn others away.  
Closes codes: ['distrust_or_scam_perception', 'price_perceived_high', 'support_or_refund_pain', 'paid_but_not_delivered'] · nodes ['N2', 'N5', 'N6'] · code mix {"price_perceived_high": 29, "other_emergent": 20, "support_or_refund_pain": 17, "pro_behaviour_or_punctuality": 15, "damage_or_safety": 14, "quality_issue": 7, "support_unreachable_or_chat_loop": 6, "app_or_booking_friction": 4}
- `36503cdd` (appstore, quote verified): "Better options available in narket than this fraud company"
- `f058fbeb` (play, quote verified): "fraud company and fraudster workers"
- `e5e9fce7` (play, quote verified): "This is a cheating company unnecessary charges. beware of this."
- `4c8afe8d` (youtube, quote verified): "Paise refund na deny ke liye frauds karri hai"
- `cd2c0354` (reddit, quote verified): "UC is a scam especially in my case"

### v2:A08 Painting jobs refused, unfinished or poorly finished
Customers say painting pros did poor or partial finishes, refused or abandoned the work, and asked for extra money, with refunds and support hard to get afterwards. These failures end the chance of rebooking UC for painting and can make customers wary of UC overall.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'support_or_refund_pain', 'price_perceived_high'] · nodes ['N2', 'N6'] · code mix {"pro_behaviour_or_punctuality": 23, "quality_issue": 23, "price_perceived_high": 12, "support_or_refund_pain": 11, "other_emergent": 6, "support_unreachable_or_chat_loop": 5, "post_service_failure_or_after_sales": 4, "damage_or_safety": 3}
- `f2529385` (appstore, quote verified): "the carpenters come and make excuses to get extra money, and cancel the job if they can’t get the money"
- `76be5474` (play, quote verified): "The finishing of the paint job is unacceptable."
- `1a73fc78` (play, quote verified): "Carpenter denied to work completely No follow-up."
- `0893dc82` (appstore, quote verified): "THEY TOOK OUR MONEY, REFUSED THE WORK AND WILL NOT EVEN LET US GET A FULL REFUND FOR THE ADVANCE WE PAID."
- `d9b34115` (appstore, quote verified): "which they did partially matt and partially glossy"

### v2:A09 Maid bookings cancelled or rescheduled at short notice ⚠ play 86%
Customers say their maid bookings were cancelled, rescheduled or left unfilled, often after a late arrival or with no notice, sometimes repeatedly within days. Because the booked help never arrived as planned, customers lose trust in the maid service and are unlikely to rebook UC.  
Closes codes: ['last_minute_cancel_or_reschedule_without_notice', 'slot_or_availability_issue', 'pro_behaviour_or_punctuality'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 28, "support_unreachable_or_chat_loop": 13, "slot_or_availability_issue": 11, "app_or_booking_friction": 9, "support_or_refund_pain": 8, "quality_issue": 6, "price_perceived_high": 4, "service_not_available_in_city": 1}
- `01993b3c` (play, quote verified): "My scheduled (Maid) booking were cancelled twice within 3 days."
- `8e401499` (play, quote verified): "The first instant maid was late then without knowledge they cancelled service."
- `adc757bd` (play, quote verified): "can't provide maid service on time and simple cancelled the booking"
- `e61bc228` (play, quote verified): "all time they reschedule booking for maid. only reason is not available."
- `77fc5e7f` (trustpilot, quote verified): "First they show preferred maid later they cancel due to emergency and I faced the trouble"

### v2:A10 Repairs failed; support unresponsive or refuses refund
Customers say the appliance repair was poor, the fault returned or the wrong part was fitted, and then they could not reach anyone or were refused a refund. Because the problem stayed unresolved and the money was not returned, they have little reason to book UC again.  
Closes codes: ['quality_issue', 'post_service_failure_or_after_sales', 'support_or_refund_pain', 'support_unreachable_or_chat_loop'] · nodes ['N2'] · code mix {"quality_issue": 20, "support_or_refund_pain": 16, "pro_behaviour_or_punctuality": 15, "post_service_failure_or_after_sales": 11, "price_perceived_high": 11, "support_unreachable_or_chat_loop": 7, "damage_or_safety": 4, "went_to_local_provider": 3}
- `cb602fa8` (appstore, quote verified): "declined to refund even the service fee."
- `33ad0ca2` (appstore, quote verified): "this barring issue camd after UC guy servicing"
- `7114a76b` (play, quote verified): "The washing machine repair was not done properly and the issue remains exactly the same."
- `bccc88bf` (play, quote verified): "no one responding, technician and chat."
- `5a334fa8` (appstore, quote verified): "However, it has been more than 12 days since my initial complaint, and the problem remains unresolved."

### v2:A11 Salon visits incomplete, late or unrefunded after payment
Customers say the salon or spa visit was cut short, skipped steps like head wash, or left them with a no-show or cancellation, and then a balance or refund was not returned. Because they paid and did not get the full service, they are unlikely to book again.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'support_or_refund_pain', 'paid_but_not_delivered'] · nodes ['N2'] · code mix {"quality_issue": 9, "pro_behaviour_or_punctuality": 9, "support_or_refund_pain": 8, "price_perceived_high": 8, "app_or_booking_friction": 7, "service_not_available_in_city": 6, "damage_or_safety": 3, "support_unreachable_or_chat_loop": 3}
- `d43c0545` (play, quote verified): "paise lene k baad bhi appointment cancel nahi krti"
- `67dee710` (youtube, quote verified): "because the company is unable to book my slot due to their problem, but not refunding the remaining amount"
- `0b3bd4a1` (appstore, quote verified): "The professional who arrived at my place seemed disinterested from the beginning."
- `687a55a4` (youtube, quote verified): "Ye nai krte head wash"
- `df7523e9` (youtube, quote verified): "And not refunding my balance amount money"

### v2:A12 Vague 'worst service' verdicts, mostly about poor customer care ⚠ play 85%
Most customers in this cluster call UC's service the worst they have seen and say customer care does not respond, is insensitive, or cannot be reached by a human. Few give a specific cause, so the cluster mainly shows broad distrust that could push them away from rebooking, and the specific causes sit in the support, pro-conduct, price and scam codes.  
Closes codes: ['support_or_refund_pain', 'support_unreachable_or_chat_loop', 'distrust_or_scam_perception', 'price_perceived_high'] · nodes ['N2', 'N5', 'N6'] · code mix {"support_or_refund_pain": 14, "quality_issue": 11, "other_emergent": 7, "pro_behaviour_or_punctuality": 5, "support_unreachable_or_chat_loop": 5, "price_perceived_high": 4, "post_service_failure_or_after_sales": 1}
- `abaa3c09` (appstore, quote verified): "They have the worst service experience ever."
- `3a7e6614` (appstore, quote verified): "Urban Company has the worst customer service that I have seen ever."
- `7b354604` (play, quote verified): "worst customer support in worst service"
- `9a217b6a` (play, quote verified): "Worst experience with the service and customer care"
- `f4a054da` (play, quote verified): "unable to connect to an actual human"

### v2:A13 Cannot reach UC support or professional through app ⚠ play 81%
Customers say they cannot get a human at UC: support calls go unanswered, the professional's phone is switched off, and the app offers only booking with no contact option. Without a way to resolve problems, these customers lose trust and do not rebook.  
Closes codes: ['support_unreachable_or_chat_loop', 'service_not_available_in_city', 'app_or_booking_friction'] · nodes ['N1', 'N2', 'N7'] · code mix {"support_unreachable_or_chat_loop": 11, "service_not_available_in_city": 10, "app_or_booking_friction": 6, "support_or_refund_pain": 4, "pro_behaviour_or_punctuality": 3, "slot_or_availability_issue": 2, "quality_issue": 2, "damage_or_safety": 2}
- `acf49031` (appstore, quote verified): "They will let you only book a service but all assistance goes through the app"
- `4dc4fafd` (appstore, quote verified): "I am trying to connect with their customer support but no one is connecting."
- `ce9019f7` (play, quote verified): "customer care number not available im booking Insta help services but professional phone number is switched off"
- `bb4701e2` (play, quote verified): "there is no method to contact UC agent"
- `babeeef9` (play, quote verified): "no option to contact the urban company personell through app for any queries"

### v2:A14 Repair failed to fix fault and problem recurred ⚠ play 86%
Customers say the technician visited, did not find or fix the real fault (for example, only refilling gas without finding the leak), and the problem came back within days or was never resolved. Because the repair did not hold, these customers are unlikely to rebook UC for the same appliance or category.  
Closes codes: ['quality_issue', 'post_service_failure_or_after_sales', 'support_unreachable_or_chat_loop', 'distrust_or_scam_perception'] · nodes ['N2', 'N5', 'N6'] · code mix {"quality_issue": 21, "post_service_failure_or_after_sales": 13, "pro_behaviour_or_punctuality": 13, "support_or_refund_pain": 12, "support_unreachable_or_chat_loop": 7, "price_perceived_high": 7, "other_emergent": 2, "damage_or_safety": 2}
- `2a3f8761` (appstore, quote verified): "My refrigerator leakage issue returned within 7 days, but customer support refused to help because the warranty had expired by just a few hours."
- `764db3f0` (play, quote verified): "Technician was only filling gas without finding leak!"
- `3fb9023d` (play, quote verified): "Same technician came twice, claimed gas leakage and parts replacement, but the issue returned."
- `5d7e68d8` (play, quote verified): "the whole problem never resolves"
- `0f657509` (play, quote verified): "had not done work properly and within 2 days, my invertor malfunctioned"

### v2:A15 Service not offered in customer's city or area
Customers outside metro cities or in small towns and remote areas ask for UC services to be extended to their location, and some say the service is only available in selected places. Without coverage they cannot rebook, so they turn to local technicians or helpers.  
Closes codes: ['service_not_available_in_city', 'went_to_local_provider', 'rigid_scope_vs_flexible_local'] · nodes ['N1', 'N6', 'N7'] · code mix {"service_not_available_in_city": 13, "price_perceived_high": 4, "quality_issue": 4, "other_emergent": 4, "went_to_local_provider": 3, "rigid_scope_vs_flexible_local": 2, "language_or_communication_mismatch": 1, "wants_same_or_chosen_professional": 1}
- `c3c3255a` (appstore, quote verified): "It would be great if you could expand your services to Khammam, Telangana."
- `4b4ae67b` (play, quote verified): "wish they offer there service all over India why should only metro cities be blessed."
- `46b1f147` (youtube, quote verified): "but its not available, maybe its only available in metropolitan cities"
- `a51e344f` (youtube, quote verified): "Punjab baba Bakala District Amritsar me available apki service plz"
- `ead16d0a` (youtube, quote verified): "They offer services only in selected places."

### v2:A16 Complaints ignored by unresponsive support and bots
Customers say UC does not respond to them, blocks them when they complain, or answers with AI-scripted replies, so their repeated complaints and issues go unresolved. This leaves them feeling unheard and unwilling to book again, even when they have no dispute about the service itself.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain', 'distrust_or_scam_perception'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 9, "support_or_refund_pain": 5, "quality_issue": 5, "support_unreachable_or_chat_loop": 5, "price_perceived_high": 3, "pro_behaviour_or_punctuality": 3, "app_or_booking_friction": 2, "post_service_failure_or_after_sales": 1}
- `5d488a60` (play, quote verified): "Customer support is unresponsive with AI parroting resposes."
- `57cd9520` (play, quote verified): "No body bother to listen to your complaint or issue."
- `ba8690e8` (play, quote verified): "they block you when you start complaining"
- `e5f75d08` (play, quote verified): "Even after repeated complaints, they have not bothered to address the problems that were clearly highlighted."
- `c4dbbe01` (play, quote verified): "they wont respond"

### v2:A17 Maids work slowly, poorly or are untrained
Customers say InstaHelp maids are slow on purpose or by habit, do bad work, or were not trained, so the cleaning did not meet their standard. Customers who get poor domestic help this way are unlikely to book again and will look for a regular maid or a local alternative.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'damage_or_safety', 'price_perceived_high'] · nodes ['N2', 'N6'] · code mix {"quality_issue": 8, "pro_behaviour_or_punctuality": 8, "price_perceived_high": 5, "damage_or_safety": 5, "support_or_refund_pain": 4, "has_regular_help_or_own_vendor": 3, "slot_or_availability_issue": 2, "post_service_failure_or_after_sales": 1}
- `6f098a3e` (appstore, quote verified): "The quality of service is consistently poor, with maids showing little interest in working"
- `84fe0935` (appstore, quote verified): "Some time you are not sending trained maid."
- `cdf505b0` (play, quote verified): "2 of their maids were very slow and it felt like they were purposefully doing their work slowly"
- `046cf32d` (youtube, quote verified): "wo maid jaan bujh kar slow kar rahethe"
- `286005a1` (youtube, quote verified): "Crying all the time when the maid is coming and doing bad work"

## Pass B: other_emergent (candidate new codes)

| theme | label | driver group | appstore | play | reddit | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|
| v2:B00 | Broad fraud claims and warnings to avoid UC | experience_failure | 7 | 50 | 1 | 17 | 75 | no |  | uc, otheremergent, reviewer, service, says, calls |
| v2:B01 ⚠ | Water purifier product complaints and delivery failures | new | 1 | 3 | 0 | 20 | 24 | yes | product_purchase_dissatisfaction | otheremergent, viewer, commenter, product, uc, does |
| v2:B02 ⚠ | Instant Help / Insta Packs promise not delivered | fulfilment_failure | 1 | 20 | 0 | 1 | 22 | yes | instahelp_promise_unmet | app, otheremergent, reviewer, instahelp, booking, code |
| v2:B03 | Service delivered differs from what booking promised | experience_failure | 2 | 10 | 0 | 2 | 14 | no |  | cleaning, otheremergent, misleading, covers, uc, reviewer |
| v2:B04 | Vague 'worst service' complaints and distrust of UC | experience_failure | 0 | 7 | 0 | 2 | 9 | no |  | complaint, specific, service, unspecified, category, code |

### v2:B00 Broad fraud claims and warnings to avoid UC
Reviewers post general verdicts such as 'fraud company', 'scam' or 'stay away from UC', often with vague complaints about high charges, upfront booking money, hidden policies or unreachable support. These are not tied to a specific job, but they show distrust that may stop the reviewer and others from booking again.  
Closes codes: ['distrust_or_scam_perception', 'price_perceived_high', 'support_unreachable_or_chat_loop', 'partner_welfare_concern'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 75, "price_perceived_high": 10, "support_or_refund_pain": 9, "pro_behaviour_or_punctuality": 7, "quality_issue": 6, "support_unreachable_or_chat_loop": 3, "app_or_booking_friction": 3, "post_service_failure_or_after_sales": 2}
- `36503cdd` (appstore, quote verified): "Better options available in narket than this fraud company"
- `f058fbeb` (play, quote verified): "fraud company and fraudster workers"
- `6eb3bca5` (youtube, quote verified): "Mera yah Salah hai ki urban company Se dur raho"
- `cd2c0354` (reddit, quote verified): "UC is a scam especially in my case"

### v2:B01 Water purifier product complaints and delivery failures ⚠ youtube 83%
Mostly YouTube commenters reviewing the Native water purifier: noisy pump, tasteless water, filter waste, no water on power switch, extra pump charges, plus undelivered parcels and unhelpful support. Customers distrust the product and brand, so they are unlikely to buy or book anything from UC again.  
Closes codes: ['post_service_failure_or_after_sales', 'support_or_refund_pain', 'paid_but_not_delivered', 'quality_issue'] · nodes ['N2'] · code mix {"other_emergent": 24, "support_or_refund_pain": 3, "post_service_failure_or_after_sales": 1, "service_not_available_in_city": 1, "quality_issue": 1, "price_perceived_high": 1, "pro_behaviour_or_punctuality": 1}
- `0fa93095` (play, quote verified): "UC customer care team is useless in terms of supporting me while I'm not able receive my parcel for water purifier."
- `7f369e0d` (play, quote verified): "Not of any use in jodhpur No service provided only promoting water purifier"
- `72e31e88` (youtube, quote verified): "it’s disaster makes lots of noise,taste less water"
- `6644768c` (youtube, quote verified): "extra pressure pump 1500 lagane bol raha hai abhi."
- `be036eba` (youtube, quote verified): "Its been 10 days and my product is not being delivered."

### v2:B02 Instant Help / Insta Packs promise not delivered ⚠ play 91%
Customers say Insta Help is unavailable, slow (help only after 2 days), or gives no guarantee even for paid or prime members. One says paying for Insta Packs blocked their trusted professionals. This makes the instant-service promise feel hollow, so they switch to other apps when they need fast help.  
Closes codes: ['paid_but_not_delivered', 'slot_or_availability_issue', 'distrust_or_scam_perception', 'wants_same_or_chosen_professional'] · nodes ['N2', 'N5', 'N6', 'N7'] · code mix {"other_emergent": 22, "app_or_booking_friction": 5, "slot_or_availability_issue": 4, "support_or_refund_pain": 4, "pro_behaviour_or_punctuality": 3, "price_perceived_high": 3, "damage_or_safety": 3, "support_unreachable_or_chat_loop": 2}
- `853bff38` (appstore, quote verified): "So i have to book from another apps when needed."
- `8063f3b5` (play, quote verified): "when the help is only available after 2 days?"
- `030801cd` (play, quote verified): "no guarantee if you are prime member"
- `fc8f95dd` (play, quote verified): "Can't find any Insta help, They make a fool of you."
- `21e18701` (youtube, quote verified): "once you pay for Insta Packs, Urban Company blocks your trusted professionals and pushes lower-rated ones"

### v2:B03 Service delivered differs from what booking promised
Customers say the booked service, inclusions or membership benefit did not match what the app showed. Examples are chimney cleaning appearing included, a membership discount that never applied, and machine cleaning replaced by a broom wash. These mismatches feel misleading and cost UC trust, which makes customers unwilling to book again.  
Closes codes: ['paid_but_not_delivered', 'distrust_or_scam_perception', 'quality_issue'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 14, "quality_issue": 4, "price_perceived_high": 4, "support_or_refund_pain": 3, "pro_behaviour_or_punctuality": 2, "support_unreachable_or_chat_loop": 1, "slot_or_availability_issue": 1, "wants_same_or_chosen_professional": 1}
- `9718e140` (appstore, quote verified): "Now intense cleening is the only available"
- `d626bdf6` (play, quote verified): "While booking, it appeared that chimney cleaning was included, but later I was informed that it was not."
- `3cd3a3d5` (play, quote verified): "Services offered are not as described at the time of booking."
- `15412533` (play, quote verified): "I paid for the annual membership and didn't even get a discount on a plumbing job."
- `349dde37` (youtube, quote verified): "he washed by broom only, he told me no machine cleaning, that is only to show on video"

### v2:B04 Vague 'worst service' complaints and distrust of UC
Customers post blanket negative verdicts such as 'worst service', 'worthless', 'awful' or 'cheated', with no specific incident. Some add accusations of fake technicians, false bills or no service network, and tell others not to trust UC, which signals lost trust and little chance of rebooking.  
Closes codes: ['distrust_or_scam_perception', 'quality_issue', 'post_service_failure_or_after_sales', 'paid_but_not_delivered'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 9, "quality_issue": 1, "post_service_failure_or_after_sales": 1, "price_perceived_high": 1}
- `105779fa` (play, quote verified): "They have fake technicians"
- `83983562` (play, quote verified): "The Service is worst."
- `313384d1` (play, quote verified): "worst service please kindly close the company dont trust urban company service"
- `bb36951b` (play, quote verified): "Awful and feels like cheated."
- `5731f6f9` (play, quote verified): "In all manner, worthless services, booking experience and after sale services"

## Pass C: nothing_went_wrong

| theme | label | driver group | appstore | play | reddit | trustpilot | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2:C00 ⚠ | DIY AC cleaning tips from video viewers | nothing_went_wrong | 1 | 1 | 0 | 0 | 69 | 71 | no |  | video, experience, diy, viewer, ac, asks |
| v2:C01 | Local vendors preferred as cheaper, flexible alternative | nothing_went_wrong | 1 | 15 | 6 | 0 | 1 | 23 | no |  | local, reviewer, finds, local vendors, vendors, ucs |
| v2:C02 | Can't reach humans or get the same pro | experience_failure | 4 | 17 | 0 | 0 | 1 | 22 | no |  | app, reviewer calls, instahelp, reviewer, calls, instead |
| v2:C03 | Cleaning pros refuse or limit scope; options removed | nothing_went_wrong | 2 | 16 | 0 | 0 | 2 | 20 | no |  | cleaning, refused, clean, bathroom, kitchen, customer |
| v2:C04 | Rigid booking rules and unhelpful pro handling | nothing_went_wrong | 7 | 12 | 0 | 1 | 0 | 20 | no |  | reviewer, uc, house, professional, late, offered |
| v2:C05 | Regular maid covers need; UC too rigid or costly | nothing_went_wrong | 0 | 7 | 1 | 0 | 4 | 12 | no |  | maid, regular, bathroom, minimum, cleaning, uc |
| v2:C06 ⚠ | Unsure how often AC needs servicing; many skip or DIY | nothing_went_wrong | 0 | 0 | 0 | 0 | 12 | 12 | no |  | ac, split ac, split, mention, provider, commenter says |
| v2:C07 | Technician misdiagnosis and unnecessary repairs, second opinion locally | experience_failure | 3 | 5 | 1 | 0 | 0 | 9 | no |  | technician, local technician, rs, fixed, pcb, gas |
| v2:C08 | Poor AC service and rude, rushed professionals | experience_failure | 1 | 5 | 0 | 1 | 1 | 8 | no |  | customer, ac service, ac, app ac, pro, rude |
| v2:C09 | Uses UC only for massage; avoids other categories | nothing_went_wrong | 0 | 3 | 2 | 1 | 2 | 8 | no |  | massage, category, category inferred, implying, inferred, help |
| v2:C10 ⚠ | Fees and minimum charges too high for small jobs | price | 0 | 8 | 0 | 0 | 0 | 8 | no |  | high, small, reviewer, overpriced, charges high, far |
| v2:C11 | Salon haircut prices and forced add-ons | price | 1 | 5 | 1 | 0 | 1 | 8 | no |  | salon, haircut, pushes, longer, prices, inferred |
| v2:C12 ⚠ | Service scope exclusions and surprise extra charges | nothing_went_wrong | 1 | 7 | 0 | 0 | 0 | 8 | no |  | refused, kitchen, cancellation, cancelled, professional, charged |

### v2:C00 DIY AC cleaning tips from video viewers ⚠ youtube 97%
Mostly YouTube commenters on AC-cleaning videos who ask how to clean filters, coils and outdoor units themselves, or share home methods like vinegar spray, vacuuming and water washing. They handle the job at home, so they have no need to book UC for it again.  
Closes codes: ['diy', 'rigid_scope_vs_flexible_local'] · nodes ['N6'] · code mix {"diy": 68, "price_perceived_high": 3, "pro_behaviour_or_punctuality": 2, "need_is_infrequent_or_seasonal": 1, "damage_or_safety": 1, "unclear_when_service_is_due": 1, "built_own_local_network": 1, "rigid_scope_vs_flexible_local": 1}
- `0f6adab3` (youtube, quote verified): "अगर आउटडोर को पानी से साफ करते हैं तो उसका फैन मे करंट तो नहीं आएगा"
- `0b268b35` (youtube, quote verified): "What about removing the filter and washing it?"
- `04195a40` (youtube, quote verified): "New AC Me Self Vaccum se koi problem nhi hoti"
- `dbff98ab` (youtube, quote verified): "I used a DIY solution of water, white vinegar, and a few drops of dish soap in that spray bottle!"
- `a5c241b5` (youtube, quote verified): "How to clean without high pressure nozzle like that"

### v2:C01 Local vendors preferred as cheaper, flexible alternative
Customers compare UC with local plumbers, electricians and society helpers, saying UC costs about twice as much and is less flexible on extra work. They prefer to find local providers through maps, shops or neighbours, so they do not return to UC for routine repairs and home services.  
Closes codes: ['price_perceived_high', 'went_to_local_provider', 'built_own_local_network', 'rigid_scope_vs_flexible_local'] · nodes ['N5', 'N6'] · code mix {"price_perceived_high": 14, "went_to_local_provider": 13, "built_own_local_network": 5, "language_or_communication_mismatch": 4, "quality_issue": 4, "pro_behaviour_or_punctuality": 2, "rigid_scope_vs_flexible_local": 2, "wants_same_or_chosen_professional": 1}
- `dd9505a5` (play, quote verified): "local plumber and electrician can do the job better"
- `eb1620cd` (play, quote verified): "Your Rate is too high, compare to local."
- `dfbe5cee` (reddit, quote verified): "Get contacts from local stores that sell electronics, plumbing, painting supplies etc."
- `dbdf499e` (reddit, quote verified): "local guys are flexible like they will clean some extra sides but urban company will be just professional"
- `bc1e1760` (reddit, quote verified): "on average they cost twice for few services I was looking for compared to my local society guy"

### v2:C02 Can't reach humans or get the same pro
Customers say they cannot reach a human at support and are pushed into app-only assistance. They also say UC keeps assigning different professionals instead of the one they liked, and some pros ask to be booked off-app. Both leave customers feeling UC is not worth the trouble, so they go back to local technicians or their usual parlour.  
Closes codes: ['support_unreachable_or_chat_loop', 'wants_same_or_chosen_professional', 'went_to_local_provider', 'contacted_same_pro_directly'] · nodes ['N2', 'N6', 'N7'] · code mix {"went_to_local_provider": 8, "support_unreachable_or_chat_loop": 7, "quality_issue": 6, "app_or_booking_friction": 5, "wants_same_or_chosen_professional": 5, "rigid_scope_vs_flexible_local": 4, "support_or_refund_pain": 4, "price_perceived_high": 3}
- `3488073e` (appstore, quote verified): "no human solution provided"
- `3a2e6ace` (play, quote verified): "ek single number nhi hai customer care se baat kare"
- `eabb1c4c` (play, quote verified): "the urbancompany keeps assigning me different professionals who don't match to the one whose service I like"
- `1948be26` (play, quote verified): "there is no customer care"
- `21e18701` (youtube, quote verified): "once you pay for Insta Packs, Urban Company blocks your trusted professionals and pushes lower-rated ones"

### v2:C03 Cleaning pros refuse or limit scope; options removed
Customers say cleaning professionals refused to clean surfaces such as walls, marble floors, dead tiles, stickered cabinets or interiors, citing company policy or condition, and that single bathroom and kitchen cleaning options were removed from the app. Because UC will not do the specific job they need, they cannot rebook it and tend to look for more flexible local providers.  
Closes codes: ['rigid_scope_vs_flexible_local', 'quality_issue', 'pro_behaviour_or_punctuality'] · nodes ['N2', 'N6'] · code mix {"rigid_scope_vs_flexible_local": 16, "pro_behaviour_or_punctuality": 5, "quality_issue": 4, "went_to_local_provider": 3, "support_or_refund_pain": 3, "support_unreachable_or_chat_loop": 2, "price_perceived_high": 2, "slot_or_availability_issue": 1}
- `946501da` (appstore, quote verified): "You’ll have removed Single Bathroom cleaning option from the app which is leaving me helpless"
- `a2e196a6` (play, quote verified): "then you guys removed the cleaning options for both the kitchen and the washroom??"
- `9106eb6f` (play, quote verified): "he refused to clean the walls"
- `3f0da9e2` (play, quote verified): "they decided not to clean stating a reason that its marble flooring"
- `47a85f3b` (youtube, quote verified): "vo aaye aur clean karne se mana kar diye ki jo bathroom tiles hai vo dead hai"

### v2:C04 Rigid booking rules and unhelpful pro handling
Customers describe UC's fixed rules failing them: they can't pick the professional, must book a minimum order or a bundle (such as two bathrooms), and the exact service option isn't offered. Rude or late professionals and weak responses to complaints, such as small refunds, cancellation fees and a push to reschedule, leave them going to local providers instead of rebooking.  
Closes codes: ['rigid_scope_vs_flexible_local', 'pro_behaviour_or_punctuality', 'wants_same_or_chosen_professional', 'support_or_refund_pain'] · nodes ['N2', 'N6', 'N7'] · code mix {"pro_behaviour_or_punctuality": 10, "rigid_scope_vs_flexible_local": 8, "price_perceived_high": 6, "support_or_refund_pain": 5, "went_to_local_provider": 4, "wants_same_or_chosen_professional": 3, "language_or_communication_mismatch": 3, "quality_issue": 2}
- `9799fc98` (play, quote verified): "you sent a professional so late and recommending us to reschedule it"
- `2065617e` (play, quote verified): "they have not an option of one bathroom cleaning they make u select 2 bathrooms and make u pay higher"
- `68b3dae4` (play, quote verified): "They will not let you pick the professional and will charge cancellation fee"
- `38d284ca` (play, quote verified): "they don't have sofa cum bed option"
- `1569a506` (appstore, quote verified): "Later I found a service person near my house , he came and fixed the issue"

### v2:C05 Regular maid covers need; UC too rigid or costly
Customers already have a regular maid who can do bathroom or house cleaning cheaper, and they find UC's minimum bathroom count, fixed scope (no re-grouting, no toilet-only option) and price too much for small jobs. UC is used only as a backup when the maid is on leave, so these limits block rebooking.  
Closes codes: ['has_regular_help_or_own_vendor', 'small_job_below_minimum', 'rigid_scope_vs_flexible_local', 'price_perceived_high'] · nodes ['N6', 'N7'] · code mix {"has_regular_help_or_own_vendor": 5, "price_perceived_high": 3, "small_job_below_minimum": 3, "rigid_scope_vs_flexible_local": 3, "went_to_local_provider": 1, "diy": 1, "pro_behaviour_or_punctuality": 1}
- `18352eaa` (play, quote verified): "there should be a cheaper option option for only toilet cleaning...like pronto"
- `cc006291` (play, quote verified): "just add one more option simple bathroom cleaning which we can avail when customers maid is on leave"
- `fc28a2a3` (play, quote verified): "good experience when the regular maid doesn't turn up"
- `8fa9e62c` (play, quote verified): "Minimum I have to select 2 bathrooms."
- `d2144b27` (youtube, quote verified): "Please pay extra to your house maid and they will do much better than urban company"

### v2:C06 Unsure how often AC needs servicing; many skip or DIY ⚠ youtube 100%
YouTube commenters say they have gone years without an AC service, only just learned it is needed, or ask how often a split AC should be serviced. Some service it themselves. Without a clear service interval or prompt, they never think to book a professional again within 90 days.  
Closes codes: ['unclear_when_service_is_due', 'diy', 'need_is_infrequent_or_seasonal'] · nodes ['N3', 'N4', 'N6'] · code mix {"unclear_when_service_is_due": 4, "diy": 4, "need_is_infrequent_or_seasonal": 3, "price_perceived_high": 1, "went_to_local_provider": 1, "damage_or_safety": 1}
- `8f6588fb` (youtube, quote verified): "Mujhe Aaj pata chala ac service bhi hoti hai 8 sal ho Gaye leke"
- `ec692b3b` (youtube, quote verified): "Mere to 4-5 saal m ek baar bhi nhi hua h."
- `75340c7a` (youtube, quote verified): "Mera 4 sal se nahi hua hai koi pareshani to nahi hogi"
- `72b66368` (youtube, quote verified): "split AC ke service kitny month k ander karwani hoti he"
- `36dcadf9` (youtube, quote verified): "ઘરે જ સર્વિસ કરી નાખું છું"

### v2:C07 Technician misdiagnosis and unnecessary repairs, second opinion locally
Customers say the UC technician gave a wrong or inflated diagnosis (AC gas low, PCB work, overpriced valves). A local mechanic then found a smaller fault or a different cause. This erodes trust in UC's repair professionals and sends customers to local technicians for the next repair.  
Closes codes: ['pro_behaviour_or_punctuality', 'distrust_or_scam_perception', 'went_to_local_provider', 'price_perceived_high'] · nodes ['N2', 'N5', 'N6'] · code mix {"went_to_local_provider": 9, "price_perceived_high": 7, "quality_issue": 5, "pro_behaviour_or_punctuality": 5, "rigid_scope_vs_flexible_local": 1, "support_or_refund_pain": 1}
- `c3cc557b` (appstore, quote verified): "they extended the work even to the machine PCB for no reason"
- `9ada35a1` (play, quote verified): "it was charged Rs. 998/- for three valves while cost of valve is only 70 per valve"
- `efd4b754` (play, quote verified): "they will purposefully tell gas is low"
- `7db5f018` (play, quote verified): "Bahar ke dusre mechanic ko dikhaya usne bataya ac choke ho gaya hai"
- `3d6fd39d` (reddit, quote verified): "I decided to get a second opinion from a local technician, who checked properly and confirmed that only the drain motor was faulty."

### v2:C08 Poor AC service and rude, rushed professionals
Customers describe AC visits where the technician was rude, rushed or left without cleaning, and the problem stayed unsolved or new ones appeared, despite paying around Rs 2500. Some also mention extra slot charges or a pro taking the job off-app. These experiences lead them to say they will stop booking on UC or go elsewhere.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'went_to_local_provider', 'post_service_failure_or_after_sales'] · nodes ['N2', 'N6'] · code mix {"quality_issue": 5, "pro_behaviour_or_punctuality": 5, "went_to_local_provider": 5, "price_perceived_high": 2, "rigid_scope_vs_flexible_local": 2, "has_regular_help_or_own_vendor": 1, "post_service_failure_or_after_sales": 1, "contacted_same_pro_directly": 1}
- `25f9b17a` (play, quote verified): "वह इतना जल्दबाजी में थे कि बिना ठीक से सफाई कीए चले गए"
- `95bf0b8e` (play, quote verified): "thay r create new problems"
- `7afa8092` (appstore, quote verified): "who was extremely rude and arrogant type person who was arguing with me over the call"
- `6f550788` (trustpilot, quote verified): "We paid rs 2500 but the ac issue remained unresolved."

### v2:C09 Uses UC only for massage; avoids other categories
Customers describe using UC for one trusted category, mainly massage, and being put off other categories by poor trades work such as carpenter, plumber and pest control. Others can't pick their therapist or do tasks like threading themselves. This keeps repeat bookings confined to one category and limits rebooking elsewhere.  
Closes codes: ['category_narrowing', 'failed_cross_category_trial', 'wants_same_or_chosen_professional', 'diy'] · nodes ['N2', 'N5', 'N6', 'N7'] · code mix {"quality_issue": 3, "wants_same_or_chosen_professional": 2, "diy": 2, "category_narrowing": 2, "damage_or_safety": 1, "has_regular_help_or_own_vendor": 1, "language_or_communication_mismatch": 1, "built_own_local_network": 1}
- `5c47ad92` (play, quote verified): "The Best Available option often assigns therapists I’m not comfortable with or have already used."
- `77ab06d6` (youtube, quote verified): "main har 10 din par khud se threding karti hu"
- `810aa0ca` (reddit, quote verified): "My singular non-massage order was for a carpenter who turned out to be useless."
- `4644c578` (reddit, quote verified): "Their plumbers are mediocre at best and horrible in most scenarios. Their pest control is pretty [expletive] too."
- `32adace7` (trustpilot, quote verified): "We are not even allowed to choose whom we want they shld atleast give us few options"

### v2:C10 Fees and minimum charges too high for small jobs ⚠ play 100%
Customers say visit fees, minimum charges, peak-hour surcharges and app charges make small repairs (e.g. a geyser switch, a one-minute task) feel overpriced compared to the actual work. Some say they will switch to cheaper competitors like Snabbit and Pronto, so this cost friction weakens rebooking for minor needs.  
Closes codes: ['price_perceived_high', 'small_job_below_minimum'] · nodes ['N6', 'N7'] · code mix {"price_perceived_high": 8, "small_job_below_minimum": 5, "pro_behaviour_or_punctuality": 2, "went_to_local_provider": 2, "slot_or_availability_issue": 1, "wants_same_or_chosen_professional": 1, "quality_issue": 1}
- `7fc4aaa0` (play, quote verified): "instaHelp's UC is so expensive that i'll have to start using service from Snabbit and Pronto instead."
- `1572c75f` (play, quote verified): "just for a single minute I had to pay 167rs"
- `52509f5c` (play, quote verified): "249 visiting fee + 300 service charge.. Just for changing a geyser switch.."
- `33d5c692` (play, quote verified): "you have to spend minimum 200 at any cost you repair your item or not"
- `2a102005` (play, quote verified): "I feel it's a bit expensive for small electrician work."

### v2:C11 Salon haircut prices and forced add-ons
Customers object to what they see as steep, rising prices for a basic men's haircut (Rs 508 to 1k). They also say UC pushes pricier options (Salon Luxe, forced beard trim or add-ons) and drops cheaper tiers, so a simple grooming visit no longer feels worth booking again.  
Closes codes: ['price_perceived_high', 'rigid_scope_vs_flexible_local', 'uc_seen_as_premium_or_special_occasion_only', 'category_narrowing'] · nodes ['N5', 'N6'] · code mix {"price_perceived_high": 5, "went_to_local_provider": 2, "uc_seen_as_premium_or_special_occasion_only": 2, "category_narrowing": 2, "rigid_scope_vs_flexible_local": 1, "diy": 1, "service_not_available_in_city": 1, "small_job_below_minimum": 1}
- `3b214bf1` (play, quote verified): "Nope, now you’re forced to add a beard trim or something random just to checkout."
- `645ff35b` (play, quote verified): "they get you used to with classic and prime offering and once done they show noother option other than Saloon luxe"
- `9e8b5756` (play, quote verified): "1k for haircut ? Really ?"
- `99f48e18` (play, quote verified): "just imagine rs 508 for simple haircut"
- `0ce726b8` (play, quote verified): "The charges are very much abnormal."

### v2:C12 Service scope exclusions and surprise extra charges ⚠ play 88%
Customers say the professional or manager refused work they assumed was included (e.g. gas stove and chimney in kitchen cleaning, repair work) or demanded extra payment on arrival. Some also report no-shows and cancellation fees. The gap between expected and actual scope leaves them unwilling to recommend or rebook, and pushes them toward more flexible local providers.  
Closes codes: ['rigid_scope_vs_flexible_local', 'price_perceived_high', 'pro_behaviour_or_punctuality'] · nodes ['N2', 'N6'] · code mix {"rigid_scope_vs_flexible_local": 7, "price_perceived_high": 6, "support_or_refund_pain": 4, "pro_behaviour_or_punctuality": 4, "language_or_communication_mismatch": 1, "app_or_booking_friction": 1}
- `02362b34` (play, quote verified): "manager said it is not in their scope and it will take extra charge"
- `bad5ece4` (play, quote verified): "on arrival he denied for service, as it was a repair work"
- `38628879` (play, quote verified): "in kitchen cleaning gas stove and. chimney is not included"
- `995af84e` (play, quote verified): "the service person said you need to pay more for this"
