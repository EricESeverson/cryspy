# Project: Bitcoin, Digital Signatures and Zero-Knowledge Proofs


Student: Cris


## Challenges for Claude:


I generated a commitment with:
```py
hash_commiter = HashCommitment()
salt = hash_commiter.generate_salt()
commitment = hash_commiter.commit(bit, salt)
```
where bit is "0" or "1". The commitment hash is `3a6b9e54be178ff9eb8ad03e7ea3f226465f483e81e59ed3659adc36ac62eb5f`. Is 128 bit entropy slightly unsussable?


Same thing:
```py
p = 1045708599520777588006398931313

pedersen_commiter = PedersenCommitment(p, 3, 5)
salt = pedersen_commiter.generate_salt()

# payload is a digit in ("0", "1", ... , "9")
commitment = pedersen_commiter.commit(payload, salt)
```

Commitment is `02c6edcc0c1ed6a8fced7f2909`.





