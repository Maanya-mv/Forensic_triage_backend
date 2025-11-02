rule suspicious_strings_in_memory {
    strings:
        $s1 = "ransom" ascii
        $s2 = "encrypt" ascii
        $s3 = "decrypt" ascii
    condition:
        any of them
}
