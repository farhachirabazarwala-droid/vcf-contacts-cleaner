# VCF Contacts Cleaner

Remove **duplicate contacts** from a `.vcf` export — safely, in one command.

Sync a second Google account, import a backup twice, switch phones: suddenly
you have 1,000+ contacts and half of them are duplicates. Deleting them by
hand takes hours. This tool does it in seconds.

## How to use

1. Export your contacts as a `.vcf` file
   - **Google Contacts:** contacts.google.com → Export → vCard
   - **Android:** Contacts app → Settings → Export
   - **iPhone:** iCloud.com/contacts → select all → Export vCard
2. Clean it:

```bash
python3 clean_contacts.py contacts.vcf
```

3. Import the generated `contacts-cleaned.vcf` back.

Want to see what it would do first? `--dry-run` reports duplicates and
writes nothing. Your original file is never modified.

## How duplicates are detected

Two contacts are duplicates if they share a phone number (compared on the
last 10 digits, so `+91 98765 43210` matches `09876543210`), an email
address, or an exact name. Merging keeps **all** unique numbers and emails
from every copy — nothing is lost, the duplicates just become one contact.

## Example

```bash
python3 clean_contacts.py examples/messy-contacts.vcf --dry-run
```

## Tests

```bash
python3 -m unittest discover tests
```

No dependencies — just Python 3.8+.

## License

MIT.
