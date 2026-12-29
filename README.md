# TW HAP Tactical Suite A.113 RC11 — Preview ONLY

This isolated branch contains the **exact RC11 candidate**, exclusively for testing. It is not the public production site and must never be merged into main directly. A.107 remains on main. The source SHA-256 is `ab9d80cde293528a6e2919f68cdd7e813e858cc38b2fd5b163c6a7e7afcdfebe`.

The preview workflow has read-only permissions, exercises actual RC11 in a disposable browser with synthetic fixture data, and does not deploy Pages or alter production. If it passes it provides an HTML artifact for test use. Live server compatibility and manual validation still required.

To test the HTML, download the file, open using a separate browser profile or private window, and do not import a live production backup without first exporting a copy. Sites under the same GitHub Pages hostname can share origin storage, even under different paths. Never replace the production Pages source; create a dedicated preview repository if a separate hosted URL is needed.

Source: development/hap-cds checkpoint e91a6fb5c9b5f90b44790e8c3893735a83f6f823. No promotion or merge without explicit approval and functional evidence.
