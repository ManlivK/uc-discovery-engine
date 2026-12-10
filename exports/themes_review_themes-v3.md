# Milestone 5 theme review (themes-v3)

Clustered locally on each item's English labelling rationale; quotes shown are the customers' verbatim, verified words. Counts are labelled items in each pass; **label sample sizes** per source: appstore 429, play 2,500, reddit 58, trustpilot 14, youtube 905 (Play is a 2,500-item sample of 4,930). ⚠ = one source is more than 80% of a theme's members.

## Pass A: Reasons (failure, fulfilment, price and other non-repeat signals)

| theme | label | driver group | appstore | play | reddit | trustpilot | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v3:A00 ⚠ | Last-minute cancellations and no-shows | fulfilment_failure | 40 | 295 | 0 | 2 | 7 | 344 | no |  | instahelp, cancelled, booking, bookings, service, stated |
| v3:A01 | Native product dissatisfaction (water purifier) | experience_failure | 21 | 80 | 0 | 2 | 152 | 255 | no |  | purifier, water, native, water purifier, buy, m1 |
| v3:A02 ⚠ | App and booking flow friction blocks rebooking | fulfilment_failure | 27 | 189 | 1 | 0 | 6 | 223 | no |  | app, service, booking, category, instahelp, service category |
| v3:A03 | AC repair failed to hold after the visit | experience_failure | 26 | 148 | 3 | 1 | 34 | 212 | no |  | ac, gas, ac service, technician, warranty, servicing |
| v3:A04 | Cleaning done poorly, skipped, or billed without delivery | experience_failure | 28 | 105 | 4 | 2 | 20 | 159 | no |  | cleaning, bathroom, bathroom cleaning, kitchen, deep, cleaning booking |
| v3:A05 | Prices and hidden charges feel high versus local providers | price | 13 | 81 | 3 | 0 | 10 | 107 | no |  | prices, high, charges, price, service, intent |
| v3:A06 ⚠ | Last-minute cancellations by UC without notice | fulfilment_failure | 17 | 82 | 0 | 0 | 2 | 101 | no |  | cancelled, booking, bookings, cancelled booking, professional, unreliable |
| v3:A07 ⚠ | Self-cleaning AC and appliances via DIY videos | nothing_went_wrong | 0 | 4 | 1 | 0 | 81 | 86 | no |  | video, diy, experience, cleaning, ac, mention |
| v3:A08 ⚠ | Poor service quality and unresponsive customer care | experience_failure | 10 | 62 | 0 | 0 | 2 | 74 | no |  | category, service, service category, poor, care, category booking |
| v3:A09 | Can't reach a human: bot loops, no helpline | experience_failure | 13 | 40 | 0 | 0 | 0 | 53 | no |  | human, ai, reach human, reach, ai support, support |
| v3:A10 | Distrust: UC seen as a scam or fraud | experience_failure | 5 | 28 | 2 | 0 | 14 | 49 | no |  | fraud, service, distrust, complaint, scammers, general |
| v3:A11 | Mixed service failures across pros, price and support | experience_failure | 12 | 23 | 2 | 1 | 6 | 44 | no |  | massage, salon, haircut, mens, gender, womens |
| v3:A12 ⚠ | Cannot reach UC support or a human | experience_failure | 5 | 35 | 0 | 0 | 1 | 41 | no |  | app, reach, use, service, category, services |
| v3:A13 ⚠ | Maid or partner late, no-show, or booking cancelled last minute | experience_failure | 3 | 35 | 0 | 1 | 2 | 41 | no |  | maid, instahelp maid, instahelp, maids, booking, cancelled |
| v3:A14 | Painting and carpentry work poor or left incomplete | experience_failure | 9 | 23 | 0 | 0 | 8 | 40 | no |  | painting, carpenter, job, paint, left, text |
| v3:A15 | Service not offered in my city or area | fulfilment_failure | 3 | 31 | 0 | 0 | 5 | 39 | no |  | cities, service, category, service category, services, city |
| v3:A16 | Appliance repair with used parts and refused refunds | experience_failure | 8 | 25 | 6 | 0 | 0 | 39 | no |  | washing machine, machine, washing, repair, technician, pcb |
| v3:A17 | Late, rude or cancelled pros and poor support | experience_failure | 11 | 20 | 0 | 1 | 1 | 33 | no |  | salon, refund, facial, did, late, support |
| v3:A18 ⚠ | Cannot reach a human; AI chatbot support loops | experience_failure | 5 | 27 | 0 | 0 | 0 | 32 | no |  | ai, chatbot, bot, agent, support, ai bot |
| v3:A19 | Maid bad work, theft and conduct failures | experience_failure | 4 | 11 | 0 | 0 | 10 | 25 | no |  | maid, maids, instahelp, regular, comment, work |
| v3:A20 | Unfixed repairs with hidden or inflated charges | experience_failure | 4 | 20 | 0 | 0 | 1 | 25 | no |  | fan, electrician, rs, visits, fault, repair |
| v3:A21 ⚠ | Professionals pressure customers for 5-star ratings | experience_failure | 3 | 17 | 0 | 0 | 1 | 21 | no |  | rating, 5star, repeat intent, intent, repeat, intent stated |

### v3:A00 Last-minute cancellations and no-shows ⚠ play 86%
Customers say the booking was cancelled or the professional never arrived, often minutes or about 30 minutes before the slot, with no warning, call or alternative offered. This leaves them stranded and makes them unlikely to rebook on UC, especially when they already paid or assigned a professional.  
Closes codes: ['last_minute_cancel_or_reschedule_without_notice', 'pro_behaviour_or_punctuality', 'instahelp_promise_unmet', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 172, "price_perceived_high": 118, "support_or_refund_pain": 78, "app_or_booking_friction": 78, "slot_or_availability_issue": 66, "support_unreachable_or_chat_loop": 55, "quality_issue": 27, "service_not_available_in_city": 11}
- `727f6127` (appstore, quote verified): "cancellation of the service is done and that too without prior information"
- `478f1e36` (appstore, quote verified): "right after the call he cancelled the booking it just took 1 min not good at all"
- `7cd36b49` (play, quote verified): "Once the worker called me 30mins before the booking and told they can't come"
- `ff839648` (trustpilot, quote verified): "After paying and assigning their professional, urban company professional [PRO_NAME] doesnt come today. And no intimation of her of not coming."
- `2515a62b` (trustpilot, quote verified): "This is a company that cancel the very last minute and leave you in the ditch."

### v3:A01 Native product dissatisfaction (water purifier)
Customers say that after buying a Native water purifier they could not get technicians, replacements or fixes, and that support calls, chats and complaints went unanswered or looped through a bot. Because the product and the after-sales promise were the main contact points, a broken after-sales experience makes them unlikely to buy or book with UC again.  
Closes codes: ['post_service_failure_or_after_sales', 'support_unreachable_or_chat_loop', 'product_purchase_dissatisfaction', 'support_or_refund_pain'] · nodes ['N2', 'N6'] · code mix {"post_service_failure_or_after_sales": 124, "quality_issue": 90, "support_or_refund_pain": 65, "support_unreachable_or_chat_loop": 61, "pro_behaviour_or_punctuality": 52, "price_perceived_high": 28, "other_emergent": 25, "app_or_booking_friction": 16}
- `e22bead2` (play, quote verified): "Worst after sales service, no one replies to their support chat."
- `facc61e6` (play, quote verified): "There are no technicians available to provide support for Native water purifiers."
- `d3474723` (youtube, quote verified): "abhi tk mera replacement nhi diya"
- `6d078910` (youtube, quote verified): "आफ्टर सेल्स जीरो है"
- `c0f9b1b0` (trustpilot, quote verified): "after service the glass tray become stukked no service person came still now after complaint raised"

### v3:A02 App and booking flow friction blocks rebooking ⚠ play 85%
Customers report the app crashing, freezing, or failing during search, ticket, and payment steps, and cannot find InstaHelp or see available slots. Bookings are also cancelled or auto-shifted without consent, so people give up on the app and are less likely to book again within 90 days.  
Closes codes: ['app_or_booking_friction', 'last_minute_cancel_or_reschedule_without_notice', 'slot_or_availability_issue', 'instahelp_promise_unmet'] · nodes ['N7'] · code mix {"app_or_booking_friction": 145, "price_perceived_high": 52, "pro_behaviour_or_punctuality": 46, "support_or_refund_pain": 46, "support_unreachable_or_chat_loop": 44, "slot_or_availability_issue": 19, "quality_issue": 14, "other_emergent": 12}
- `d1ce1557` (appstore, quote verified): "I booked my 3rd slot gets auto shifted to next day 7am without my permission"
- `6caf9b89` (appstore, quote verified): "The app is very very slow , can’t even select the service"
- `f5a13cc1` (appstore, quote verified): "App will stop working when you search, open a ticket or trying to pay."
- `5e5aa0f3` (play, quote verified): "automatically canceling my booking for insta help 3 times"
- `82152734` (youtube, quote verified): "Urban app lo search chesa ekkada insta help ledhu"

### v3:A03 AC repair failed to hold after the visit
Customers say the AC fix stopped working within days or weeks, or got worse after a gas refill or part replacement, and some report the pro never showed up or was rude. Support then did not resolve the problem or refund the payment, so they feel the service was wasted money and will not rebook UC for AC work.  
Closes codes: ['quality_issue', 'post_service_failure_or_after_sales', 'support_or_refund_pain', 'pro_behaviour_or_punctuality'] · nodes ['N2'] · code mix {"quality_issue": 122, "pro_behaviour_or_punctuality": 97, "post_service_failure_or_after_sales": 74, "support_or_refund_pain": 66, "price_perceived_high": 52, "damage_or_safety": 44, "support_unreachable_or_chat_loop": 37, "app_or_booking_friction": 14}
- `e423236d` (play, quote verified): "even after that AC is not working fine"
- `5fc2dbad` (play, quote verified): "the quality of gas refilling was so cheap that it destroyed my ac"
- `144d808f` (youtube, quote verified): "It worked for 4 days and has now stopped cooling."
- `635277a8` (reddit, quote verified): "right after the day the warranty period ended , the AC started leaking , and now Urban Company arent responding to any complaints/emails"
- `6f550788` (trustpilot, quote verified): "We paid rs 2500 but the ac issue remained unresolved."

### v3:A04 Cleaning done poorly, skipped, or billed without delivery
Customers say the bathroom or room clean was incomplete, barely done, or not done at all, and some were charged for a service they did not receive or were billed for another service. Paying for work that is not delivered makes customers unlikely to book UC again within 90 days.  
Closes codes: ['quality_issue', 'paid_but_not_delivered', 'damage_or_safety', 'pro_behaviour_or_punctuality'] · nodes ['N2'] · code mix {"pro_behaviour_or_punctuality": 72, "quality_issue": 58, "support_or_refund_pain": 45, "price_perceived_high": 30, "rigid_scope_vs_flexible_local": 21, "damage_or_safety": 19, "support_unreachable_or_chat_loop": 16, "app_or_booking_friction": 15}
- `4c7e2bab` (appstore, quote verified): "they simply asked me to pay for another service"
- `610e9063` (play, quote verified): "Took 4000 for room clean but room was only cleaned like 10%"
- `4fd861a0` (play, quote verified): "The lady just can't clean properly. She is not capable."
- `d8b47a35` (youtube, quote verified): "they didn't clean my Bathroom. it's become worse"
- `ea0a875f` (youtube, quote verified): "The Urban Company didn't clean my Bathroom. I have the video."

### v3:A05 Prices and hidden charges feel high versus local providers
Customers say UC's charges are high, unpredictable, or padded with fees such as minimum booking amounts, consultation or touch charges, and price swings, and that local providers cost much less for the same small job. Because the perceived cost gap pushes them toward local alternatives, these customers are unlikely to rebook with UC for routine needs.  
Closes codes: ['price_perceived_high', 'went_to_local_provider', 'small_job_below_minimum'] · nodes ['N6', 'N7'] · code mix {"price_perceived_high": 93, "pro_behaviour_or_punctuality": 12, "support_or_refund_pain": 12, "quality_issue": 9, "went_to_local_provider": 8, "app_or_booking_friction": 7, "other_emergent": 3, "slot_or_availability_issue": 3}
- `0afaca98` (play, quote verified): "charges are so much high. More than local service"
- `045983a4` (play, quote verified): "They charge just for touching any item."
- `b0cd7733` (play, quote verified): "Too much overhead costs with confusing actual cost"
- `080fbd0e` (reddit, quote verified): "UC has a minimum booking of around â‚¹500, which doesn't make sense for just a few fans."
- `bc1e1760` (reddit, quote verified): "on average they cost twice for few services I was looking for compared to my local society guy"

### v3:A06 Last-minute cancellations by UC without notice ⚠ play 81%
Customers say UC or the professional cancels bookings at the last minute, often just minutes before the slot or on the scheduled day, and sometimes without any intimation. Because the booking fails without warning and refunds can be partial, customers lose trust and do not rebook.  
Closes codes: ['last_minute_cancel_or_reschedule_without_notice', 'pro_behaviour_or_punctuality', 'support_or_refund_pain', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 61, "support_or_refund_pain": 30, "app_or_booking_friction": 30, "slot_or_availability_issue": 20, "support_unreachable_or_chat_loop": 15, "price_perceived_high": 9, "quality_issue": 8, "other_emergent": 7}
- `e0d3c7ea` (appstore, quote verified): "They book it and cancel at last minute- do not rely on this urban company"
- `bf7b5876` (play, quote verified): "they cancel at the last moment."
- `c2241438` (play, quote verified): "they cancelled my booking automatically from their without any intimation"
- `13a710c1` (play, quote verified): "cancels booking on the scheduled day"
- `cdb90191` (play, quote verified): "has so much of authority to cancel the bookings 3 times just 2-3 minutes before the appointment time"

### v3:A07 Self-cleaning AC and appliances via DIY videos ⚠ youtube 94%
Viewers of AC and appliance cleaning videos ask how to do the job themselves, including whether vacuuming, washing or high-pressure water will damage parts, and some say they already clean their own units. This means they are not hiring anyone, so they will not rebook UC for this need unless a cleaning or safety concern pushes them back to a professional.  
Closes codes: ['diy', 'damage_or_safety'] · nodes ['N2', 'N6'] · code mix {"diy": 67, "service_not_available_in_city": 7, "price_perceived_high": 5, "other_emergent": 3, "quality_issue": 3, "support_unreachable_or_chat_loop": 2, "damage_or_safety": 2, "need_is_infrequent_or_seasonal": 1}
- `0f6adab3` (youtube, quote verified): "अगर आउटडोर को पानी से साफ करते हैं तो उसका फैन मे करंट तो नहीं आएगा"
- `0b268b35` (youtube, quote verified): "What about removing the filter and washing it?"
- `5af7d542` (youtube, quote verified): "high pressure water can easily collapse the thin and fragile coil cooler fins"
- `8037f019` (youtube, quote verified): "Vaccum cleaner se dhul nahi nikalte hai kya"
- `04195a40` (youtube, quote verified): "New AC Me Self Vaccum se koi problem nhi hoti"

### v3:A08 Poor service quality and unresponsive customer care ⚠ play 84%
Customers say the service was poor and not worth the money, and that customer support gave no response or help when something went wrong. Many say they would never book again, so the failures in both the work and the support channel drive them away from UC.  
Closes codes: ['quality_issue', 'support_or_refund_pain', 'support_unreachable_or_chat_loop', 'post_service_failure_or_after_sales'] · nodes ['N2'] · code mix {"quality_issue": 27, "support_or_refund_pain": 22, "support_unreachable_or_chat_loop": 20, "pro_behaviour_or_punctuality": 18, "app_or_booking_friction": 7, "other_emergent": 7, "post_service_failure_or_after_sales": 7, "damage_or_safety": 4}
- `e946c178` (appstore, quote verified): "Pathetic Service and Customer Support"
- `47073dc1` (appstore, quote verified): "the quality of work was not worth the money spent"
- `52acfc06` (play, quote verified): "NO Customer Support... their services have gone badly down."
- `64109bf0` (play, quote verified): "no support from customer care"
- `c30257a5` (play, quote verified): "after sales service is zero no grievance redressal mechanism after completion of service"

### v3:A09 Can't reach a human: bot loops, no helpline
Customers say they cannot get past the AI chatbot to a real person, with no working customer care number, callback, or escalation, so the bot repeatedly misreads or loops on their issue. Being unable to reach anyone to fix a problem makes them unlikely to book UC again within 90 days.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain', 'app_or_booking_friction'] · nodes ['N2', 'N7'] · code mix {"support_unreachable_or_chat_loop": 51, "app_or_booking_friction": 9, "pro_behaviour_or_punctuality": 5, "quality_issue": 4, "support_or_refund_pain": 4, "price_perceived_high": 2, "language_or_communication_mismatch": 1, "small_job_below_minimum": 1}
- `c617318e` (appstore, quote verified): "There's no easy way to reach an actual person."
- `04acee2c` (appstore, quote verified): "Customer care support not available. Even no customer care contact number. AI reply only."
- `3c1de683` (appstore, quote verified): "Keeps going in circles, will waste 30 mins of your time at the minimum"
- `84ba141c` (play, quote verified): "you have to talk to AI literally and it acts dumb rather than understanding the issue and will not even connect to customer care"
- `193cc24f` (play, quote verified): "there is no way to connect to human..AI chatboat enabled which not answering properly"

### v3:A10 Distrust: UC seen as a scam or fraud
Many customers call UC a cheating, fraudulent or scam company, some tying this to unnecessary charges, advance payment demands, or workers they see as fraudsters. Once a customer sees UC as dishonest, they will not rebook, whatever the quality of a single visit.  
Closes codes: ['distrust_or_scam_perception', 'price_perceived_high', 'paid_but_not_delivered', 'pro_behaviour_or_punctuality'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 21, "price_perceived_high": 18, "pro_behaviour_or_punctuality": 11, "quality_issue": 8, "support_or_refund_pain": 6, "damage_or_safety": 6, "support_unreachable_or_chat_loop": 3, "app_or_booking_friction": 3}
- `36503cdd` (appstore, quote verified): "Better options available in narket than this fraud company"
- `5a377c5a` (play, quote verified): "they also scam you by making you pay in advance for the service"
- `f058fbeb` (play, quote verified): "fraud company and fraudster workers"
- `e5e9fce7` (play, quote verified): "This is a cheating company unnecessary charges. beware of this."
- `cd2c0354` (reddit, quote verified): "UC is a scam especially in my case"

### v3:A11 Mixed service failures across pros, price and support
Customers describe unrelated breakdowns: late or no-show professionals, poor work or hygiene, rising prices, unhelpful AI support, and refunds not paid after a cancelled slot. Because the quotes share no single cause, this cluster is a catch-all for experience failures, and each strand drives non-return on its own.  
Closes codes: ['pro_behaviour_or_punctuality', 'quality_issue', 'price_perceived_high', 'support_unreachable_or_chat_loop'] · nodes ['N2', 'N6'] · code mix {"price_perceived_high": 14, "quality_issue": 13, "pro_behaviour_or_punctuality": 11, "support_or_refund_pain": 9, "app_or_booking_friction": 8, "damage_or_safety": 6, "service_not_available_in_city": 5, "support_unreachable_or_chat_loop": 3}
- `de7de0cd` (appstore, quote verified): "Their prices have been steadily increasing"
- `67dee710` (youtube, quote verified): "because the company is unable to book my slot due to their problem, but not refunding the remaining amount"
- `8dab426e` (appstore, quote verified): "The customer support system is awful, the AI bot is useless and there is no human service available to chat/call."
- `218fe50a` (appstore, quote verified): "she did not turn up on time"
- `ab4717d8` (youtube, quote verified): "hygiene nahi hota its all messed up at home"

### v3:A12 Cannot reach UC support or a human ⚠ play 85%
Customers say they cannot contact customer care, a human, or the professional: calls go unanswered, support sits only in the app, and some say they were blocked after complaining. Without a way to resolve problems, they do not trust UC enough to book again within 90 days.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain', 'app_or_booking_friction', 'paid_but_not_delivered'] · nodes ['N2', 'N7'] · code mix {"support_unreachable_or_chat_loop": 16, "app_or_booking_friction": 10, "service_not_available_in_city": 7, "pro_behaviour_or_punctuality": 6, "support_or_refund_pain": 5, "other_emergent": 3, "slot_or_availability_issue": 3, "quality_issue": 2}
- `acf49031` (appstore, quote verified): "They will let you only book a service but all assistance goes through the app"
- `4dc4fafd` (appstore, quote verified): "I am trying to connect with their customer support but no one is connecting."
- `ce9019f7` (play, quote verified): "customer care number not available im booking Insta help services but professional phone number is switched off"
- `ba8690e8` (play, quote verified): "they block you when you start complaining"
- `f70b00fa` (play, quote verified): "I can't reach your app."

### v3:A13 Maid or partner late, no-show, or booking cancelled last minute ⚠ play 85%
Customers say the maid or partner arrived late, never came, or left without notice, and some had their bookings cancelled at short notice, sometimes repeatedly. Missed or cancelled visits with no warning break trust in the service and make customers less likely to rebook.  
Closes codes: ['pro_behaviour_or_punctuality', 'last_minute_cancel_or_reschedule_without_notice', 'slot_or_availability_issue'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 30, "support_unreachable_or_chat_loop": 16, "slot_or_availability_issue": 13, "app_or_booking_friction": 12, "support_or_refund_pain": 7, "quality_issue": 5, "price_perceived_high": 4, "other_emergent": 2}
- `fd3ade80` (appstore, quote verified): "This happened twice in a month time when partner did not arrive on time"
- `01993b3c` (play, quote verified): "My scheduled (Maid) booking were cancelled twice within 3 days."
- `07af9fe9` (play, quote verified): "she went home without even informing that she won't be coming"
- `adc757bd` (play, quote verified): "can't provide maid service on time and simple cancelled the booking"
- `45cfc440` (play, quote verified): "the time the partner have not arrived"

### v3:A14 Painting and carpentry work poor or left incomplete
Customers say the painting or carpentry job was badly finished, only partly done, or abandoned after the professional refused or left mid-job, and that support did not resolve it or refund the advance. Because a half-finished or botched job leaves the customer with a problem to fix, they are unlikely to rebook UC for the next home-improvement need.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'support_or_refund_pain', 'support_unreachable_or_chat_loop'] · nodes ['N2'] · code mix {"pro_behaviour_or_punctuality": 22, "quality_issue": 22, "price_perceived_high": 12, "support_or_refund_pain": 11, "other_emergent": 7, "support_unreachable_or_chat_loop": 6, "post_service_failure_or_after_sales": 4, "damage_or_safety": 3}
- `76be5474` (play, quote verified): "The finishing of the paint job is unacceptable."
- `79a74226` (appstore, quote verified): "Company never bothered to appoint any replacement, leaving me at the mercy of painters and or workers."
- `0893dc82` (appstore, quote verified): "THEY TOOK OUR MONEY, REFUSED THE WORK AND WILL NOT EVEN LET US GET A FULL REFUND FOR THE ADVANCE WE PAID."
- `d9b34115` (appstore, quote verified): "which they did partially matt and partially glossy"
- `c64f5cc8` (youtube, quote verified): "this type bad work in ahmedabad"

### v3:A15 Service not offered in my city or area
Customers in small towns, remote districts and non-metro areas say UC does not operate where they live, so they cannot book at all and see it as a metro-only service. Because they never get to a first booking there, they cannot rebook within 90 days.  
Closes codes: ['service_not_available_in_city'] · nodes ['N1', 'N7'] · code mix {"service_not_available_in_city": 13, "quality_issue": 11, "price_perceived_high": 6, "pro_behaviour_or_punctuality": 4, "support_or_refund_pain": 4, "other_emergent": 3, "went_to_local_provider": 3, "app_or_booking_friction": 2}
- `c3c3255a` (appstore, quote verified): "It would be great if you could expand your services to Khammam, Telangana."
- `b2f8762e` (play, quote verified): "Very difficult to get services in my area"
- `4b4ae67b` (play, quote verified): "wish they offer there service all over India why should only metro cities be blessed."
- `46b1f147` (youtube, quote verified): "but its not available, maybe its only available in metropolitan cities"
- `a51e344f` (youtube, quote verified): "Punjab baba Bakala District Amritsar me available apki service plz"

### v3:A16 Appliance repair with used parts and refused refunds
Customers say repairs were done with old or second-hand parts, or the work failed soon after, and they were overcharged for parts that cost far less elsewhere. When they asked for refunds or help, support refused or did not resolve it, so they feel cheated and will not rebook for appliance repairs.  
Closes codes: ['quality_issue', 'distrust_or_scam_perception', 'price_perceived_high', 'support_or_refund_pain'] · nodes ['N2', 'N5', 'N6'] · code mix {"quality_issue": 20, "support_or_refund_pain": 16, "pro_behaviour_or_punctuality": 15, "price_perceived_high": 12, "post_service_failure_or_after_sales": 11, "support_unreachable_or_chat_loop": 7, "damage_or_safety": 4, "went_to_local_provider": 4}
- `cb602fa8` (appstore, quote verified): "declined to refund even the service fee."
- `3b048d4d` (play, quote verified): "washing machine body was replaced by Second hand Used Old body"
- `203002a1` (play, quote verified): "in the name of changing a valve the charged 980 extra which was literally available on Amazon for 264 rs"
- `69e146a9` (appstore, quote verified): "the so called new part (entire drum assembly) replaced was an old or used one"
- `b37b9dad` (reddit, quote verified): "any way I can get my 250 service charge back from them , angry on the fraud the trying to pull"

### v3:A17 Late, rude or cancelled pros and poor support
Customers describe professionals who did not turn up, were rude or unprofessional, or had bookings cancelled at the last minute. They also report support that is unreachable, bot-driven or unhelpful on refunds, which makes them unlikely to book again within 90 days.  
Closes codes: ['pro_behaviour_or_punctuality', 'last_minute_cancel_or_reschedule_without_notice', 'support_or_refund_pain', 'support_unreachable_or_chat_loop'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 22, "support_or_refund_pain": 17, "quality_issue": 14, "app_or_booking_friction": 6, "support_unreachable_or_chat_loop": 5, "price_perceived_high": 5, "damage_or_safety": 3, "slot_or_availability_issue": 3}
- `ed42253a` (appstore, quote verified): "The worst customer care that too only bot."
- `45450a56` (play, quote verified): "the lady didn't come to my location didn't even answer to calls."
- `3b096b2b` (play, quote verified): "the appointment was cancelled just one hour before the scheduled time."
- `66be2a3d` (play, quote verified): "they cancelled my booking 4 to 5 times in a day"
- `52652ff6` (appstore, quote verified): "the lady who was assigned gog adament and very rudely kept saying that she will not doe peel off"

### v3:A18 Cannot reach a human; AI chatbot support loops ⚠ play 84%
Customers say support is only an AI chatbot that does not understand them, with no path to an agent or callback, even in emergencies or after many attempts. Because they cannot get a missed or cancelled booking resolved, they lose trust and are unlikely to book with UC again within 90 days.  
Closes codes: ['support_unreachable_or_chat_loop', 'support_or_refund_pain', 'pro_behaviour_or_punctuality'] · nodes ['N2'] · code mix {"support_unreachable_or_chat_loop": 31, "pro_behaviour_or_punctuality": 16, "app_or_booking_friction": 15, "support_or_refund_pain": 7, "price_perceived_high": 5, "quality_issue": 1, "slot_or_availability_issue": 1}
- `00074d75` (appstore, quote verified): "The support is just a random AI chat which doesn’t understand anything"
- `7f858006` (appstore, quote verified): "No human contact after 100 attempts No call back"
- `e68cd38e` (appstore, quote verified): "has zero path to an actual human even in case of emergencies"
- `11719462` (play, quote verified): "I chat at Help but replied by AI simply saying that professional is not picking phone"
- `7becf9ed` (play, quote verified): "there is no proper customer support, no option to speak to an agent, and no satisfactory explanation"

### v3:A19 Maid bad work, theft and conduct failures
Customers describe maids who do poor or slow work, show little interest, cancel last minute, or make them feel unsafe, including one case of theft by an InstaHelp maid. Repeated failures like these make customers avoid rebooking, and some add that the price is too high for the result they got.  
Closes codes: ['quality_issue', 'pro_behaviour_or_punctuality', 'damage_or_safety'] · nodes ['N2'] · code mix {"pro_behaviour_or_punctuality": 11, "quality_issue": 8, "damage_or_safety": 8, "price_perceived_high": 5, "support_or_refund_pain": 5, "has_regular_help_or_own_vendor": 3, "slot_or_availability_issue": 2, "app_or_booking_friction": 2}
- `6f098a3e` (appstore, quote verified): "The quality of service is consistently poor, with maids showing little interest in working"
- `a8157ee4` (appstore, quote verified): "I could have hired 2 maids they could have done the same job in less than half the amount I paid"
- `afbe5622` (play, quote verified): "We had a major safety issue with UC. A maid was sent through Insta help who we caught stealing money"
- `286005a1` (youtube, quote verified): "Crying all the time when the maid is coming and doing bad work"
- `2cb26880` (youtube, quote verified): "They have repeatedly made me traumatized and scared by maid action"

### v3:A20 Unfixed repairs with hidden or inflated charges
Customers say the electrician or technician did not fix the fault, then added visit fees, asked for inflated repair amounts, or refused a refund after the booking closed. Because they feel charged for a job that was not done and treated as cheated, they are unlikely to book UC again.  
Closes codes: ['quality_issue', 'price_perceived_high', 'distrust_or_scam_perception', 'support_or_refund_pain'] · nodes ['N2', 'N5', 'N6'] · code mix {"quality_issue": 17, "price_perceived_high": 13, "pro_behaviour_or_punctuality": 10, "post_service_failure_or_after_sales": 8, "support_or_refund_pain": 6, "damage_or_safety": 3, "support_unreachable_or_chat_loop": 2, "other_emergent": 1}
- `843ee249` (play, quote verified): "electrician tried to cheat me for 2500, inverter fuse went wrong but he tried portraying as board went wrong"
- `fb4aae11` (play, quote verified): "They advertise ₹149 repair, then secretly add ₹99 visiting charges + tax."
- `e032e049` (play, quote verified): "they are asking me 900 rs for rapairment"
- `a2dcddce` (play, quote verified): "told me that a refund was not possible because the booking was completed"
- `538722e4` (play, quote verified): "they will come and say it can mot be fixed will take service fee because it's pre paid only"

### v3:A21 Professionals pressure customers for 5-star ratings ⚠ play 81%
Customers say professionals ask them to rate 5 stars right after the job, and the app keeps showing rating prompts even after they have already rated. This pressure makes the experience feel unprofessional and intrusive, which weakens the trust needed for a customer to book again. The cluster is mixed: a few quotes (stolen items, refund delays, argument over scope) belong to other codes.  
Closes codes: ['pro_behaviour_or_punctuality', 'app_or_booking_friction', 'support_or_refund_pain', 'damage_or_safety'] · nodes ['N2', 'N7'] · code mix {"pro_behaviour_or_punctuality": 12, "quality_issue": 5, "app_or_booking_friction": 4, "support_unreachable_or_chat_loop": 1, "price_perceived_high": 1, "other_emergent": 1, "damage_or_safety": 1, "support_or_refund_pain": 1}
- `85642e1c` (play, quote verified): "repeatedly asks for rating but only when you give 5 stars to the professional."
- `8cf1d680` (play, quote verified): "this is totally unprofessional. We r not book them for listening to their problems."
- `9e221271` (play, quote verified): "Attendants ask us to rate 5 stars."
- `93b050da` (play, quote verified): "lots of app issues are there, they are sending a rating option again in spite of the rating several times for professional"
- `d8d80667` (play, quote verified): "professionals should be restrained from asking to do review immediately after the jobs"

## Pass B: other_emergent (candidate new codes)

| theme | label | driver group | appstore | play | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|
| v3:B00 | Public reviews venting distrust and lack of support | experience_failure | 6 | 34 | 5 | 45 | no |  | app, complaint, instahelp, covers, service, category |
| v3:B01 | Booked scope differs from what was delivered | fulfilment_failure | 2 | 18 | 4 | 24 | yes | service_scope_misrepresented | cleaning, booked, provider, covers, misleading, booking |
| v3:B02 ⚠ | Native water purifier performance and delivery complaints | experience_failure | 1 | 3 | 19 | 23 | no |  | purifier, product, review, failure, m1, does |
| v3:B03 | Generic fraud and scam accusations against UC | experience_failure | 1 | 4 | 4 | 9 | no |  | fraud, experience, general, distrust, generic, distrust coded |
| v3:B04 ⚠ | Unfair payment and cancellation terms, for customers and pros | price | 1 | 8 | 0 | 9 | yes | unfair_payment_or_cancellation_terms | payment, cancellation, job, booking, fairness, view |
| v3:B05 | Deterred by viral video; privacy and staff concerns | out_of_scope | 1 | 1 | 6 | 8 | yes | deterred_by_public_video_or_reputation | video, painting, experience, review, home, prospective |
| v3:B06 | UC seen as profit-first, exploiting customers and partners | experience_failure | 1 | 5 | 1 | 7 | yes | profit_over_people_perception | partners, service, professionals, policies, cause, unfair |
| v3:B07 ⚠ | Opaque terms or charges | price | 1 | 6 | 0 | 7 | yes | opaque_policies_or_misleading_communication | platform, app, rule, undisclosed, deleted, service experience |
| v3:B08 ⚠ | Unclear exclusions, parts markup, middleman distrust | price | 1 | 5 | 0 | 6 | yes | unclear_scope_or_parts_markup | parts, alleged, need, service, existing, repeat intent |

### v3:B00 Public reviews venting distrust and lack of support
Short app-store, Play and YouTube reviews say UC is untrustworthy, has no callable support, and that InstaHelp or product purchases are not worth it. Some customers say they now book from other apps like Snabbit, so the failure pushes them to competitors.  
Closes codes: ['distrust_or_scam_perception', 'support_unreachable_or_chat_loop', 'instahelp_promise_unmet', 'product_purchase_dissatisfaction'] · nodes ['N2', 'N5', 'N6', 'N7'] · code mix {"other_emergent": 45, "quality_issue": 5, "support_unreachable_or_chat_loop": 5, "pro_behaviour_or_punctuality": 5, "price_perceived_high": 5, "app_or_booking_friction": 5, "support_or_refund_pain": 5, "slot_or_availability_issue": 3}
- `313384d1` (play, quote verified): "worst service please kindly close the company dont trust urban company service"
- `fc8f95dd` (play, quote verified): "Can't find any Insta help, They make a fool of you."
- `21e18701` (youtube, quote verified): "once you pay for Insta Packs, Urban Company blocks your trusted professionals and pushes lower-rated ones"
- `8ae65f99` (appstore, quote verified): "Since there’s no option or way to get support from them, I have decided to rate them in AppStore."
- `f181389d` (appstore, quote verified): "There is no customer support that we can call."

### v3:B01 Booked scope differs from what was delivered
Customers say the service listing or video showed inclusions such as chimney cleaning, machine deep cleaning or a subscription benefit. The professional then did less, refused the job, or the benefit was not honoured, sometimes with money still deducted. This misleading scope breaks trust and makes customers unwilling to book again.  
Closes codes: ['paid_but_not_delivered', 'distrust_or_scam_perception', 'quality_issue', 'rigid_scope_vs_flexible_local'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 24, "quality_issue": 6, "support_or_refund_pain": 6, "price_perceived_high": 4, "slot_or_availability_issue": 4, "pro_behaviour_or_punctuality": 3, "app_or_booking_friction": 2, "support_unreachable_or_chat_loop": 1}
- `ed2a9c02` (play, quote verified): "The service amount was refunded, but the 6-month subscription was not."
- `d626bdf6` (play, quote verified): "While booking, it appeared that chimney cleaning was included, but later I was informed that it was not."
- `3cd3a3d5` (play, quote verified): "Services offered are not as described at the time of booking."
- `c66caa51` (youtube, quote verified): "they said they will not do the deep cleaning and they deducted the money also"
- `349dde37` (youtube, quote verified): "he washed by broom only, he told me no machine cleaning, that is only to show on video"

### v3:B02 Native water purifier performance and delivery complaints ⚠ youtube 83%
Customers, mostly on YouTube review comments, complain about the UC Native water purifier itself: loud pump noise, tasteless water, no water during power cuts, heavy filter waste, extra pressure pump charges, and failed or missing deliveries. Poor support when the product fails or never arrives, plus the push to sell purifiers instead of services, damages trust in UC beyond this product.  
Closes codes: ['product_purchase_dissatisfaction', 'post_service_failure_or_after_sales', 'support_or_refund_pain', 'paid_but_not_delivered'] · nodes ['N2', 'N6'] · code mix {"other_emergent": 23, "support_or_refund_pain": 3, "service_not_available_in_city": 1, "quality_issue": 1, "price_perceived_high": 1, "pro_behaviour_or_punctuality": 1}
- `0fa93095` (play, quote verified): "UC customer care team is useless in terms of supporting me while I'm not able receive my parcel for water purifier."
- `2cda3301` (youtube, quote verified): "kitna sound kar raha hai r.o ka pump"
- `72e31e88` (youtube, quote verified): "it’s disaster makes lots of noise,taste less water"
- `6644768c` (youtube, quote verified): "extra pressure pump 1500 lagane bol raha hai abhi."
- `4cb13d71` (youtube, quote verified): "Kyu hame liya hai but switch of power hua toh pani nhi aata"

### v3:B03 Generic fraud and scam accusations against UC
Customers call UC a fraud company or say its workers are scammers, and warn others off, mostly without describing a specific incident. This general distrust makes them look for alternatives and discourages them from booking again.  
Closes codes: ['distrust_or_scam_perception', 'price_perceived_high', 'quality_issue'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 9, "price_perceived_high": 2, "quality_issue": 1, "damage_or_safety": 1}
- `36503cdd` (appstore, quote verified): "Better options available in narket than this fraud company"
- `4c25b59b` (play, quote verified): "fraud company teaches various ways to loot a coustomer."
- `4c75e251` (play, quote verified): "scammers. dont take any service from them. they will scam you."
- `f058fbeb` (play, quote verified): "fraud company and fraudster workers"
- `a5b1b086` (youtube, quote verified): "Urban Company are scammers."

### v3:B04 Unfair payment and cancellation terms, for customers and pros ⚠ play 89%
Customers and professionals describe money-related unfairness: penalties for cancelling, a partial refund after UC cancelled, advance payment seen as a scam, a lower-tier pro sent after a higher-tier payment, and commission or discounts taken from pros. Several also say UC cancelled the booking and they could not reschedule, which erodes trust and makes them unlikely to book again.  
Closes codes: ['paid_but_not_delivered', 'last_minute_cancel_or_reschedule_without_notice', 'partner_welfare_concern', 'distrust_or_scam_perception'] · nodes ['N2', 'N5', 'N6', 'N7'] · code mix {"other_emergent": 9, "price_perceived_high": 2, "pro_behaviour_or_punctuality": 2, "support_or_refund_pain": 2, "support_unreachable_or_chat_loop": 2, "quality_issue": 1, "app_or_booking_friction": 1}
- `6eb3cd26` (appstore, quote verified): "Company cancelled my service I paid 150 rs and refunded only 50 rs"
- `58b76254` (play, quote verified): "They repeat this often and make us pay the penalty stating it will unfair to the replacement."
- `7516d934` (play, quote verified): "today on 6 oct the urban company cancelled the booking and I am not even able to reschedule it."
- `7908ffd4` (play, quote verified): "gold staff ki payment lene k baad standard bhej dete hn"
- `869273bf` (play, quote verified): "ye company apne customer ko jo discount deti wo amount apne professional se cut karti hai"

### v3:B05 Deterred by viral video; privacy and staff concerns
Several YouTube commenters say a video made them or others drop UC, and one says they will never call or recommend it. Others raise privacy and consent (photos of the home taken without permission) or staff conduct (a male stylist assigned to a female client, no dress code). These worries put off prospective customers before they book.  
Closes codes: ['distrust_or_scam_perception', 'damage_or_safety', 'pro_behaviour_or_punctuality'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 8}
- `e74e25eb` (play, quote verified): "Your policies of taking photos of the house without my permission"
- `2b4f9413` (youtube, quote verified): "dusre bhi aapka video dekh ke soche ki ye nahi karvaye"
- `16919b03` (youtube, quote verified): "i will never call them nor suggest anyone."
- `65bc4b22` (youtube, quote verified): "After watching this video, I will go for another option rather then UC"
- `3fecf3d0` (youtube, quote verified): "Why did they assign male stylist for female client?!"

### v3:B06 UC seen as profit-first, exploiting customers and partners
Customers say UC cares only about its own profit and commissions, and gives little value to customers or to the professionals who do the work. Some of them tell others to stay away. This is a brand-level loss of goodwill rather than one failed booking, and it discourages rebooking and recommending.  
Closes codes: ['partner_welfare_concern', 'distrust_or_scam_perception', 'price_perceived_high'] · nodes ['N5', 'N6'] · code mix {"other_emergent": 7, "app_or_booking_friction": 1, "support_or_refund_pain": 1, "price_perceived_high": 1, "slot_or_availability_issue": 1}
- `1c1aa436` (play, quote verified): "company apna fayda dekhti h bas customer or worker ki koi value nhi h"
- `73c02c9b` (play, quote verified): "there is neither benefit of customer nor the agent. only company gets the profit"
- `25521b8a` (play, quote verified): "so basically they hijacked the traditional house help services and simply eating their comissions"
- `0b898210` (play, quote verified): "urban company system was not good because don't support any partners"
- `6eb3bca5` (youtube, quote verified): "Mera yah Salah hai ki urban company Se dur raho"

### v3:B07 Opaque terms or charges ⚠ play 86%
Customers say UC applies unclear policies it does not disclose at booking, sends promotional or misleading ads through service-update notifications, and in some cases refuses orders or removes professionals unfairly. These transparency and fairness complaints erode trust in the platform itself, so customers boycott it or stop booking regardless of the service.  
Closes codes: ['distrust_or_scam_perception', 'app_or_booking_friction', 'partner_welfare_concern', 'other_emergent'] · nodes ['N5', 'N6', 'N7'] · code mix {"other_emergent": 7, "pro_behaviour_or_punctuality": 1, "app_or_booking_friction": 1, "quality_issue": 1}
- `be4dafa8` (appstore, quote verified): "They have their own unclear policies which they do not disclose at time of booking"
- `554c9534` (play, quote verified): "they still sent ads through the "Order Updates" channel"
- `bbd184ad` (play, quote verified): "Misleading false advertising through notification. Please show coupon codes will full terms in notification."
- `03bb2fdd` (play, quote verified): "Now Don't booking in urban company because they didn't have platform rule they follow from nobroker"
- `862e3066` (play, quote verified): "not giving work to muslim people and removing them"

### v3:B08 Unclear exclusions, parts markup, middleman distrust ⚠ play 83%
Customers say UC does not make clear what is excluded from a service. They also allege parts were billed at double the rate while being passed off as company-supplied, and they see UC as an ineffective middleman or even a 'thief company'. This erodes trust in the price and scope they were quoted, which discourages rebooking; a few related quotes ask about or note services UC does not offer.  
Closes codes: ['price_perceived_high', 'distrust_or_scam_perception', 'paid_but_not_delivered', 'support_or_refund_pain'] · nodes ['N2', 'N5', 'N6'] · code mix {"other_emergent": 6, "support_or_refund_pain": 2, "price_perceived_high": 1, "language_or_communication_mismatch": 1}
- `a4d0cf88` (play, quote verified): "chhor company hai isase Koi service mat le"
- `78c3ee8c` (play, quote verified): "not a very good and effective coordination and middle man app"
- `158813ec` (play, quote verified): "billing clients at double the rate while misrepresenting them as genuine company-supplied items"
- `b73ede9c` (play, quote verified): "company is not clear with the things which is excluded"

## Pass C: nothing_went_wrong

| theme | label | driver group | appstore | play | reddit | trustpilot | youtube | ALL | new? | suggested code | keywords |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v3:C00 ⚠ | DIY AC cleaning instead of booking | nothing_went_wrong | 0 | 2 | 0 | 0 | 68 | 69 | no |  | video, experience, diy, ac, cleaning, mention |
| v3:C01 | Doubted UC diagnosis → switched to local technician | experience_failure | 4 | 16 | 2 | 1 | 18 | 41 | no |  | ac, technician, repair, service, rs, fixed |
| v3:C02 | Rigid service scope; maid or local covers the gap | nothing_went_wrong | 6 | 23 | 0 | 0 | 2 | 31 | no |  | cleaning, refused, kitchen, booked, deep, fee |
| v3:C03 | Off-app: known providers, or pros asking for direct booking | nothing_went_wrong | 3 | 21 | 4 | 0 | 2 | 31 | no |  | app, instead, professional, recommends, instahelp, snabbit |
| v3:C04 | Prefer cheaper local vendors over UC | price | 1 | 15 | 2 | 0 | 1 | 19 | no |  | local, local vendors, vendors, service, prefer local, prefer |
| v3:C05 | Bathroom cleaning scope too rigid; maid covers it | nothing_went_wrong | 1 | 9 | 1 | 0 | 5 | 16 | no |  | bathroom, maid, bathroom cleaning, booking, regular, cleaning |
| v3:C06 | Can't choose the professional or the scope | nothing_went_wrong | 4 | 11 | 0 | 1 | 0 | 16 | no |  | late, offered, rebooking, cancellation, professional, booking |
| v3:C07 ⚠ | Minimum fees make small jobs not worth booking | nothing_went_wrong | 0 | 7 | 0 | 0 | 1 | 8 | no |  | professionals, small, charged, minutes, overpriced, fee |

### v3:C00 DIY AC cleaning instead of booking ⚠ youtube 97%
Mostly YouTube commenters asking how to clean their own AC (washing, vacuum, nozzle, inverter units) and worrying about water or pressure damage, so they handle it themselves instead of hiring. A few Play reviewers say UC declines a job as out of scope or lacks the option, then the pro offers to do it off the record.  
Closes codes: ['diy', 'rigid_scope_vs_flexible_local', 'contacted_same_pro_directly'] · nodes ['N6'] · code mix {"diy": 67, "price_perceived_high": 3, "rigid_scope_vs_flexible_local": 2, "need_is_infrequent_or_seasonal": 1, "support_unreachable_or_chat_loop": 1, "went_to_local_provider": 1, "built_own_local_network": 1, "pro_behaviour_or_punctuality": 1}
- `0b268b35` (youtube, quote verified): "What about removing the filter and washing it?"
- `f2519ea3` (youtube, quote verified): "Can we do it for inverter AC like this?"
- `04195a40` (youtube, quote verified): "New AC Me Self Vaccum se koi problem nhi hoti"
- `a5c241b5` (youtube, quote verified): "How to clean without high pressure nozzle like that"

### v3:C01 Doubted UC diagnosis → switched to local technician
Customers with AC or water purifier repairs say the UC technician insisted on rules like a mandatory gas top-up, lacked parts, or left the fault unresolved after payment. A local technician then diagnosed the real problem more cheaply or flexibly. This pushes them to local mechanics for repairs instead of rebooking UC, and several also became distrustful of UC for appliance repair.  
Closes codes: ['went_to_local_provider', 'rigid_scope_vs_flexible_local', 'quality_issue', 'pro_behaviour_or_punctuality'] · nodes ['N2', 'N6'] · code mix {"went_to_local_provider": 17, "price_perceived_high": 14, "quality_issue": 13, "pro_behaviour_or_punctuality": 12, "rigid_scope_vs_flexible_local": 7, "need_is_infrequent_or_seasonal": 4, "unclear_when_service_is_due": 4, "diy": 4}
- `44f419ed` (play, quote verified): "said it is company rule I can't service ac without gas topup"
- `7db5f018` (play, quote verified): "Bahar ke dusre mechanic ko dikhaya usne bataya ac choke ho gaya hai"
- `bc546c2f` (youtube, quote verified): "After opening the cover they informed me they need some parts not available with them."
- `3d6fd39d` (reddit, quote verified): "I decided to get a second opinion from a local technician, who checked properly and confirmed that only the drain motor was faulty."
- `6f550788` (trustpilot, quote verified): "We paid rs 2500 but the ac issue remained unresolved."

### v3:C02 Rigid service scope; maid or local covers the gap
Customers say the professional refused or limited the job on arrival, for example not cleaning walls, interiors or cabinets with stickers, or working only on fabric 'per company policy'. Some were also charged a cancellation fee or told to pre-clean and rebook, so they turned to local providers who do the extra or custom work, which lowers the chance of booking UC again.  
Closes codes: ['rigid_scope_vs_flexible_local', 'went_to_local_provider', 'pro_behaviour_or_punctuality', 'price_perceived_high'] · nodes ['N2', 'N6'] · code mix {"rigid_scope_vs_flexible_local": 22, "pro_behaviour_or_punctuality": 10, "price_perceived_high": 9, "quality_issue": 7, "support_or_refund_pain": 7, "app_or_booking_friction": 5, "language_or_communication_mismatch": 4, "went_to_local_provider": 3}
- `8d167e76` (appstore, quote verified): "They also said they only work on fabric part as per the company policy."
- `1c92afbe` (play, quote verified): "they don't want to clean the interiors and they are charging 1000+ for cancellation"
- `bde8719b` (play, quote verified): "they said first I need to get it cleaned and then book again"
- `9106eb6f` (play, quote verified): "he refused to clean the walls"
- `61921b66` (youtube, quote verified): "you denied the service because the kitchen cabinets had some stickers"

### v3:C03 Off-app: known providers, or pros asking for direct booking
Customers say they would rather use local technicians, store-recommended contacts, saved handyman numbers or a specific professional's direct number than book through the app. Some are pushed off-app by pros who ask to be booked directly, or by pro mismatch and unavailability. That leaves UC as a one-time option, and repeat bookings go to a local network or a direct contact.  
Closes codes: ['went_to_local_provider', 'built_own_local_network', 'contacted_same_pro_directly', 'wants_same_or_chosen_professional'] · nodes ['N5', 'N6', 'N7'] · code mix {"went_to_local_provider": 10, "wants_same_or_chosen_professional": 6, "price_perceived_high": 6, "quality_issue": 6, "language_or_communication_mismatch": 5, "support_unreachable_or_chat_loop": 5, "rigid_scope_vs_flexible_local": 4, "contacted_same_pro_directly": 4}
- `f147015d` (appstore, quote verified): "they demand to book them personally on their contact number other than the app"
- `136623ef` (play, quote verified): "Better to take services of your area's lacalites."
- `d521c3bc` (youtube, quote verified): "Phone no mil sakta h cleaning wale ka"
- `dfbe5cee` (reddit, quote verified): "Get contacts from local stores that sell electronics, plumbing, painting supplies etc."
- `c632e578` (reddit, quote verified): "People usually have the numbers of their regular handymen saved, you can get them from there."

### v3:C04 Prefer cheaper local vendors over UC
Customers say UC charges are too high compared with local technicians, plumbers, electricians or society vendors, especially for small jobs, so they choose local providers instead. A few add that local providers are more flexible or do the job better, so UC loses repeat bookings on price and scope even when nothing went wrong.  
Closes codes: ['price_perceived_high', 'went_to_local_provider', 'rigid_scope_vs_flexible_local', 'small_job_below_minimum'] · nodes ['N6', 'N7'] · code mix {"price_perceived_high": 14, "went_to_local_provider": 13, "quality_issue": 5, "language_or_communication_mismatch": 3, "pro_behaviour_or_punctuality": 2, "built_own_local_network": 2, "support_or_refund_pain": 1, "other_emergent": 1}
- `81b41cb3` (play, quote verified): "Price are too high for minimal services, i will go for local workers"
- `99ba97bf` (play, quote verified): "they take too much fees on small services too making it costly"
- `eb1620cd` (play, quote verified): "Your Rate is too high, compare to local."
- `dbdf499e` (reddit, quote verified): "local guys are flexible like they will clean some extra sides but urban company will be just professional"
- `bc1e1760` (reddit, quote verified): "on average they cost twice for few services I was looking for compared to my local society guy"

### v3:C05 Bathroom cleaning scope too rigid; maid covers it
Customers say UC's bathroom cleaning forces a minimum of two bathrooms, has no single or simple option, and pros refuse some surfaces (marble, 'dead' tiles) or work like re-grouting. Because UC feels inflexible and pricey for small jobs, they fall back on their regular maid or a local provider, who is cheaper and more flexible.  
Closes codes: ['rigid_scope_vs_flexible_local', 'small_job_below_minimum', 'has_regular_help_or_own_vendor', 'price_perceived_high'] · nodes ['N6', 'N7'] · code mix {"rigid_scope_vs_flexible_local": 6, "pro_behaviour_or_punctuality": 4, "has_regular_help_or_own_vendor": 4, "price_perceived_high": 3, "small_job_below_minimum": 3, "diy": 2, "damage_or_safety": 1, "went_to_local_provider": 1}
- `cc006291` (play, quote verified): "just add one more option simple bathroom cleaning which we can avail when customers maid is on leave"
- `d3e69f13` (play, quote verified): "there is no option for 1 bathroom cleaning"
- `3f0da9e2` (play, quote verified): "they decided not to clean stating a reason that its marble flooring"
- `8fa9e62c` (play, quote verified): "Minimum I have to select 2 bathrooms."
- `c9ce85ae` (reddit, quote verified): "You can ask your maid and pay extra of you need an affordable option."

### v3:C06 Can't choose the professional or the scope
Customers say UC's fixed options and policies leave them no control. They can't book a single bathroom or a sofa-cum-bed, can't pick or keep their professional, and face cancellation fees or blocked options. This inflexibility, along with some late-arrival and refund complaints, pushes them toward local providers who adapt to what they need.  
Closes codes: ['rigid_scope_vs_flexible_local', 'wants_same_or_chosen_professional', 'pro_behaviour_or_punctuality', 'price_perceived_high'] · nodes ['N2', 'N6', 'N7'] · code mix {"rigid_scope_vs_flexible_local": 7, "pro_behaviour_or_punctuality": 6, "price_perceived_high": 5, "support_or_refund_pain": 4, "wants_same_or_chosen_professional": 4, "went_to_local_provider": 3, "quality_issue": 2, "language_or_communication_mismatch": 2}
- `4631ba42` (play, quote verified): "the UC back-end team blocks those options for your future bookings"
- `2065617e` (play, quote verified): "they have not an option of one bathroom cleaning they make u select 2 bathrooms and make u pay higher"
- `68b3dae4` (play, quote verified): "They will not let you pick the professional and will charge cancellation fee"
- `84203dd2` (play, quote verified): "they give random reasons on why they change ur helper"
- `38d284ca` (play, quote verified): "they don't have sofa cum bed option"

### v3:C07 Minimum fees make small jobs not worth booking ⚠ play 88%
Customers say app fees, peak-hour surcharges and minimum charges (e.g. Rs 167-200) make small jobs like minor electrical work or a quick fix feel overpriced. Some also complain about scope limits and being unable to choose the professional. Together these make UC feel poor value for minor, routine needs, so they do not rebook.  
Closes codes: ['small_job_below_minimum', 'price_perceived_high', 'rigid_scope_vs_flexible_local'] · nodes ['N6', 'N7'] · code mix {"price_perceived_high": 7, "pro_behaviour_or_punctuality": 4, "small_job_below_minimum": 4, "wants_same_or_chosen_professional": 2, "quality_issue": 2, "rigid_scope_vs_flexible_local": 1, "slot_or_availability_issue": 1, "went_to_local_provider": 1}
- `458c2060` (play, quote verified): "they say for peak hours they charge extra 30vrs which is not fair"
- `84d52310` (play, quote verified): "App charges are more then the actual service charge."
- `1572c75f` (play, quote verified): "just for a single minute I had to pay 167rs"
- `33d5c692` (play, quote verified): "you have to spend minimum 200 at any cost you repair your item or not"
- `2a102005` (play, quote verified): "I feel it's a bit expensive for small electrician work."
