import ipaddress                                    # to check whether a string is a valid IP address
import re                                           # for checking hostname 

# pydantic is the library FastAPI uses to read and check incoming JSON
# field_validator lets you write a check for one field
# model_validator lets you write a check that looks at several fields together
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

# Literal limits a value to a few exact choices 
from typing import Optional, Literal

# ============================================================================================================================
#                                                       USER RECORDS
# ============================================================================================================================

class SignupInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)

class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)

class ChangePasswordInput(BaseModel):
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6)

# numbers must start with + and the country code, 7 to 15 digits in total
# +92 (Pakistan) is the only country with an extra rule: its numbers must have the exact Pakistani mobile length
def clean_phone(value: str) -> str:
    # remove the characters people normally type between digit groups
    cleaned = re.sub(r"[ \-()]", "", value)

    if cleaned.startswith("+92"):
        # Pakistan: +92, then 3, then 9 more digits (10 digits after +92)
        if not re.fullmatch(r"\+923\d{9}", cleaned):
            raise ValueError("Pakistani numbers must look like +92 300 1234567")
    else:
        # any other country: + and the country code (not starting with 0), 7 to 15 digits in total
        if not re.fullmatch(r"\+[1-9]\d{6,14}", cleaned):
            raise ValueError("Phone must start with + and the country code, 7 to 15 digits, like +44 20 7946 0958")

    return cleaned

class UserRecordCreate(BaseModel):
    name: str = Field(min_length=1)
    phone: str = Field(min_length=1)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v):
        return clean_phone(v)

class UserRecordUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v):
        # phone is optional when updating, so only check it if it was sent
        return clean_phone(v) if v is not None else v

# ============================================================================================================================
#                                                       DNS RECORDS
# ============================================================================================================================

DNSType = Literal["A", "AAAA", "CNAME", "MX"]

# A regular expression (re) is a pattern that a string either matches or doesn’t 
# We’ll use one to check that a hostname is made of valid parts, like www.example.com

r"""
^ means “the start of the string.”
$ means “the end of the string.” Together they force the whole string to match, not just part of it.
[a-z0-9] means “one character that is a lowercase letter or a digit.”
[a-z0-9-] is the same set plus a hyphen.
{0,61} means “repeat the previous thing 0 to 61 times.”
? means “optional,” so the previous group may appear once or not at all.
* means “repeat the previous group zero or more times.”
\. means a literal dot. A plain . in a regex means “any character,” so the backslash is needed.

---> PIECE 1: `(?=.{1,253}$)`
This is a lookahead, a check that doesn't use up any characters. 
It says: “from here to the end of the string there are between 1 and 253 characters of any kind.” 
That enforces the DNS rule that a full hostname can't be longer than 253 characters. If the string is longer, the match fails.

---> PIECE 2: `([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)`
This is one label, a section between dots. In www.example.com the labels are `www`, `example` and `com`. Read it left to right.
- [a-z0-9] is the first character, which must be a letter or digit.
- ([a-z0-9-]{0,61} [a-z0-9])? is an optional rest of the label. 
It has up to 61 letters, digits or hyphens in the middle, and then a last character that must be a letter or digit.
So a label is 1 to 63 characters, and it can't start or end with a hyphen. `a` is valid (just the first character). `my-site` is valid. 
`-bad` and `bad-` are not.

---> PIECE 3: `(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*`
This is the same label shape with a dot in front, and `*` lets it repeat zero or more times.
It covers the rest of the name: `.example`, `.com`, and so on. Zero repeats is allowed, so a single word like `localhost` also passes.

"""

# a hostname is labels separated by dots
HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)"
    r"(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$"
)

# lowercase, remove trailing dot, check it looks like a hostname
def clean_hostname(value: str) -> str:

    # .strip() removes spaces and newlines from both ends
    # .lower() makes everything lowercase
    # .rstrip(".") removes dots from the right end only
    value = value.strip().lower().rstrip(".")

    # if the value doesn't match the format of a valid hostname regex
    if not HOSTNAME_RE.match(value):
        raise ValueError("Invalid hostname")
    # return hostname
    return value

# "mx" -> "MX" (runs before the Literal check)
# if given value is a string, return it in upper_case
# else do nothing
def upper_type(value):
    return value.upper() if isinstance(value, str) else value

# INPUT: CREATE A DNS RECORD
class DNSRecordCreate(BaseModel):
    name: str                                                             # hostname
    type: DNSType                                                         # A, AAAA, CNAME, MX
    value: str                                                            # value of type
    ttl: int = Field(default = 3600, ge = 60, le = 86400)                 # OPTIONAL (defaults to 3600)
    priority: Optional[int] = Field(default = None, ge = 0, le = 65535)   # MX only, so OPTIONAL

    # CONVERT TO UPPERCASE BEFORE CHECKING 
    # cls and @classmethod are required, idk why exactly
    # says to run this function for the "type" field, and mode = "before" means run it before pydantic validates the type against DNSType
    @field_validator("type", mode = "before")
    @classmethod
    def fix_type(cls, v):
        return upper_type(v)

    # CLEAN THE HOSTNAME (TRIM TRAILING or LEADING SPACES AND CONVERT TO LOWERCASE)
    # run this for "name" field. It runs after pydantic confirms it's a string
    @field_validator("name")
    @classmethod
    def check_name(cls, v):
        return clean_hostname(v)

    # runs after all fields have been checked and set
    # at that point, self is the finished object so we can access it
    # it evaluates multiple fields together: needed because value depends on type
    @model_validator(mode = "after")
    def check_value_for_type(self):

        # if IPv4 address
        if self.type == "A":
            try:
                # self.value.strip() removes stray spaces
                # ipaddress.IPv4Address(...) tries to read the string as an IPv4 address
                self.value = str(ipaddress.IPv4Address(self.value.strip()))
            except ValueError:
                raise ValueError("A record value must be an IPv4 address")
            
        # if IPv6 address
        elif self.type == "AAAA":
            try:
                # self.value.strip() removes stray spaces
                # ipaddress.IPv6Address(...) tries to read the string as an IPv6 address
                self.value = str(ipaddress.IPv6Address(self.value.strip()))
            except ValueError:
                raise ValueError("AAAA record value must be an IPv6 address")
            
        # CNAME or MX: the value must be a hostname, not an IP
        else:   
            try:
                # checks if it is an IP address of either kind, and sets is_ip to true
                ipaddress.ip_address(self.value.strip())
                is_ip = True
            except ValueError:
                is_ip = False
            # if it's an IP, we reject the record
            if is_ip:
                raise ValueError("CNAME/MX value must be a hostname, not an IP")

            # if it's not an ip, we clean the hostname
            self.value = clean_hostname(self.value)
            # check for CNAME
            if self.type == "CNAME" and self.value == self.name:
                raise ValueError("CNAME cannot point to itself")
        # MX record priority check
        if self.type == "MX" and self.priority is None:
            raise ValueError("MX record needs a priority")
        # Invalid priority if not MX
        if self.type != "MX" and self.priority is not None:
            raise ValueError("Only MX records have a priority")

        # return
        return self

# LOOKUP: resolve a name or an IP (forward, typed, reverse)
class DNSRecordLookup(BaseModel):

    # optional because all three types of lookup need different fields
    name: Optional[str] = None
    ip: Optional[str] = None
    type: Optional[DNSType] = None

    # run this function before type is checked against DNSType
    @field_validator("type", mode = "before")
    @classmethod
    def fix_type(cls, v):
        return upper_type(v)

    # run after validating that name is a string
    @field_validator("name")
    @classmethod
    def check_name(cls, v):
        return clean_hostname(v) if v else v

    # run after validating that ip is a string
    @field_validator("ip")
    @classmethod
    def check_ip(cls, v):
        # if no value, return as is
        if not v:
            return v
        try:
            # return cleaned ip string
            return str(ipaddress.ip_address(v.strip()))
        except ValueError:
            # invalid ip
            raise ValueError("Invalid IP address")

    # run after the self object is finished
    @model_validator(mode = "after")
    def check_combination(self):
        # no record requires both name and ip
        if self.name and self.ip:
            raise ValueError("Send either name or ip, not both")
        # a record requires either a name or an ip
        if not self.name and not self.ip:
            raise ValueError("Send a name or an ip")
        # if there's an ip, it's reverse lookup, and it doesn't need a type
        if self.ip and self.type:
            raise ValueError("Reverse lookup does not take a type")
        # return self object
        return self

    # LOOKUP TYPE
    # make it accessible as an attribute accesible via .
    @property
    def kind(self) -> str:
        if self.ip:
            return "reverse"
        if self.type:
            return "typed"
        return "forward"

# MODIFICATION: change some fields of an existing record
class DNSRecordUpdate(BaseModel):

    # optional because we don't know which fields the user wants to update
    name: Optional[str] = None
    type: Optional[DNSType] = None
    value: Optional[str] = None
    ttl: Optional[int] = Field(default = None, ge = 60, le = 86400)
    priority: Optional[int] = Field(default = None, ge = 0, le = 65535)

    # run before type is validated against DNSType
    @field_validator("type", mode = "before")
    @classmethod
    def fix_type(cls, v):
        return upper_type(v)

    # run after validating that name is a string
    @field_validator("name")
    @classmethod
    def check_name(cls, v):
        return clean_hostname(v) if v else v

    # SHOULD BE AT LEAST ONE FIELD TO CHANGE
    # run after the self object is finished
    @model_validator(mode = "after")
    def at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("Send at least one field to change")
        return self

# DELETION: which record to remove
class DNSRecordDelete(BaseModel):
    # id must be an int greater than 0
    id: int = Field(gt = 0)

