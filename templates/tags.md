# Tag & Group Taxonomy
Used by `aitag` (Laya decision model), `ainote`, `aisearch`, and `ai --tag`.

## Groups
- `identity`: government ID, SSN, driver license, passport, immigration, personal profile info (name, age, birthday, address, phone), or passwords, Wi-Fi, PINs, and account credentials
- `personal`: family, spouse, friends, people, pets, hobbies, favorites, personal preferences, hardware/gadgets, home/property/housing, car/vehicle, or travel
- `finance`: bank account, bank statement, credit card, invoice, utility bill, receipt, tax form, insurance policy, or stock investing
- `medical`: medical report, clinical summary, prescription, lab result, allergy, doctor visit, or health insurance
- `work`: source code, programming, software project, resume/CV, job/career, salary, or legal/employment contract
- `learning`: book, course, tutorial, research paper, study guide, or technical reference
- `notes`: quote, proverb, philosophy, reflection, todo list, reminder, or general memo

## Tags
- `ssn` [identity]: SSN, Social Security number, ITIN, or national tax identification number
- `drivers-license` [identity]: driver license or DMV driving permit
- `passport` [identity]: passport, travel visa, green card, USCIS, or immigration document
- `profile` [identity]: personal info about myself such as my name, age, birthday, birth date, height, address, email, or phone number
- `credentials` [identity]: account login, Wi-Fi password, PIN, recovery code, license key, or membership number
- `family` [personal]: family member, spouse, wife, husband, partner, child, parent, or relative
- `friends` [personal]: friend, best friend, buddy, social contact, or person I know
- `hardware` [personal]: keyboard, switches, computer, monitor, peripheral, gadget, or desk setup
- `preferences` [personal]: personal taste, favorite flower, favorite food, coffee, gift idea, routine, habit, or lifestyle preference
- `housing` [personal]: home, apartment, real estate, property survey, deed, lease, mortgage, rent, HOA, or landlord
- `vehicle` [personal]: car, vehicle, VIN, license plate, auto registration, or car maintenance
- `travel` [personal]: flight, airline check-in, hotel, itinerary, boarding pass, trip plan, or travel reservation
- `banking` [finance]: bank account, bank statement, client statement, routing number, credit card, debit card, or wire transfer
- `invoice` [finance]: invoice, utility bill, fee payment, or payment due statement
- `receipt` [finance]: purchase receipt or order confirmation
- `tax` [finance]: tax return, dividend, W-2, or 1099 tax form
- `investing` [finance]: stock portfolio, ticker watchlist, trading strategy, brokerage account, or investment allocation
- `insurance` [finance]: insurance policy, auto insurance, home or renters insurance, life insurance, or claim
- `contract` [work]: legal contract, agreement, severance agreement, NDA, or employment offer
- `code` [work]: source code, programming script, CLI snippet, or software config file
- `career` [work]: resume, CV, job search, interview, salary, or performance review
- `medical` [medical]: medical report, clinical summary, prescription, lab result, allergy, doctor visit, or health insurance
- `learning` [learning]: book note, course takeaway, tutorial, research paper, or study summary
- `reflection` [notes]: quote, proverb, saying, maxim, philosophy, or life reflection
- `todo` [notes]: todo item, task, reminder, shopping list, or action item
- `notes` [notes]: general personal note, idea, or memo

## Resources
Used by `ainote` to tag which personal resources a note or activity **uses** (`uses_resources` / `uses:<resource>`) or **grows** (`grows_resources` / `grows:<resource>`).
- `time`: time, hours, schedule, calendar availability, or long-term commitment
- `money`: money, budget, spending, cost, fee, income, savings, or financial wealth
- `energy`: physical energy, stamina, sleep, rest, or recovery capacity
- `focus`: mental focus, deep attention, cognitive bandwidth, or willpower
- `health`: physical health, fitness, nutrition, longevity, or mental well-being
- `knowledge`: knowledge, understanding, research insights, domain expertise, or wisdom
- `skills`: practical skills, craft, technical mastery, or hands-on capability
- `relationships`: relationships, family bonds, friendships, trust, or community support
- `career`: career trajectory, reputation, portfolio, achievements, or professional growth
- `network`: professional network, contacts, mentors, collaborations, or social capital
- `equipment`: hardware, tools, workspace, gear, software assets, or physical infrastructure
