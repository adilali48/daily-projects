"""Original fictional tickets written separately for each split."""

TRAIN = {
    "access": """
forgot my password and cannot sign in
reset link goes to an expired page
locked out of my account after several attempts
verification code never arrives on my phone
cannot log in with my email address
two factor authentication stopped working
my password reset email is missing
change the phone number for account recovery
sign in says incorrect credentials
need help recovering my username
account login is disabled
lost the device used for verification
cannot access my user profile after logout
reset my passcode for the portal
""",
    "billing": """
charged twice for the monthly subscription
credit card payment was declined
invoice shows an incorrect total
unexpected fee on my statement
need a receipt for the transaction
change the card used for automatic payments
my card was debited but checkout failed
wrong sales tax applied to the bill
payment confirmation did not arrive
update my billing address
how can I pay the outstanding balance
monthly subscription price is different from agreed
bank transfer is not reflected in my balance
charged even though the purchase failed
""",
    "delivery": """
where is my order shipment
tracking number has not updated
package is late and still in transit
parcel was marked delivered but never arrived
courier left the box at the wrong address
when will the item be shipped
delivery went to an old address
track a missing package
item arrived after the promised date
shipping address needs correction before dispatch
the driver could not find my apartment
parcel tracking says warehouse pickup
shipment is stuck at the sorting facility
delivery window changed without notice
""",
    "returns": """
want to return an unwanted product
need a refund after sending the item back
request an exchange for the wrong size
how can I cancel my order before it ships
received a damaged product and need replacement
return label is not included in the box
send back shoes because they do not fit
can I get my money back for a faulty item
cancel my purchase and refund the order
where to drop off the returned item
refund status for a completed return
exchange the incorrect color
return authorization has not arrived
need a replacement for broken merchandise
""",
    "technical": """
app crashes as soon as it opens
website page shows a blank screen
upload button freezes when clicked
cannot download the pdf from the dashboard
application is very slow after update
error message when saving settings
images are not loading in the browser
search results page fails to render
mobile app keeps crashing on launch
file upload fails with a server error
dashboard graph does not display
website layout is broken on small screens
export feature stopped working
browser hangs when opening the report
""",
}

VALIDATION = {
    "access": """
password recovery message never came through
login screen rejects my valid credentials
new phone cannot generate authentication codes
my user account is suspended after failed sign in
""",
    "billing": """
my statement contains two identical debits
please issue a VAT invoice for my payment
card details won't save for the renewal
charged a service fee I did not expect
""",
    "delivery": """
tracking shows the parcel moving nowhere
courier delivered to an unknown neighbor
could you check the dispatch date
package did not reach the destination
""",
    "returns": """
send the shirt back in a different size
the wrong model arrived can I exchange it
cancel and get back the money for my order
please send the prepaid return label
""",
    "technical": """
blank page when running the dashboard
the file download produces an error
application closes whenever I open a report
upload progress gets stuck at ninety percent
""",
    "review": """
do you sponsor student hackathons
where are the headquarters located
how can I apply for an internship
please send information about franchise opportunities
what are your environmental goals
can you suggest a dinner recipe
""",
}

TEST = {
    "access": """
unable to log into the account after changing my password
recovery link no longer valid when I open it
the one time verification text never comes
my authenticator was lost with my phone
help me regain access to my profile
portal refuses to recognize my login
I cannot remember the username for this account
the app says my credentials are invalid
""",
    "billing": """
two charges appeared for a single renewal
please correct the amount on the invoice
debit card rejected at the payment step
looking for a proof of purchase receipt
my payment went through but balance stayed the same
the bill includes an extra tax amount
automatic subscription payment used my old card
unexpected debit appeared on the bank statement
""",
    "delivery": """
parcel still at a distribution center three days later
my tracking link says delivered but nothing is here
can you arrange shipping to my new apartment
what day is the courier expected to arrive
order hasn't left the warehouse yet
driver dropped off the shipment at another house
shipment updates have been missing since Monday
need an estimated arrival time for this package
""",
    "returns": """
item is defective and I want a replacement
I'd like to exchange this jacket for a larger one
can you stop the order and issue a refund
the return parcel was received but refund is pending
please explain how to send the product back
sent me the wrong variation can I swap it
where can I print the label to return my purchase
product does not fit so I need my money back
""",
    "technical": """
the search tool stopped responding since yesterday
every time I launch the app it closes itself
the screen goes white when I click settings
report download fails with a 500 response
the mobile website doesn't resize properly
image gallery will not render in my browser
upload of the spreadsheet hangs indefinitely
exporting records now takes several minutes
""",
    "review": """
do you offer graduate employment positions
can your company partner with our research lab
what is the weather in Lahore tomorrow
please provide your press contact details
requesting information on carbon footprint
would you consider sponsoring a local sports team
is there a scholarship program for students
which languages does your company operate in
""",
}


def records(split: dict[str, str]) -> list[tuple[str, str]]:
    return [
        (message.strip(), label)
        for label, block in split.items()
        for message in block.splitlines()
        if message.strip()
    ]
