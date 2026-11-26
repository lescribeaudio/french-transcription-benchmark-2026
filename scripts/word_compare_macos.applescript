-- Automatisation Microsoft Word (macOS) : Révision > Comparer -> compteur natif + export PDF (barré rouge dans le texte)
-- Usage : osascript word_compare_macos.applescript <original_docx> <revised_docx> <output_pdf> [output_compared_docx]

on run argv
	if (count of argv) < 3 then
		error "Usage: osascript word_compare_macos.applescript <original_docx> <revised_docx> <output_pdf> [output_compared_docx]"
	end if

	set origPosix to item 1 of argv
	set revPosix to item 2 of argv
	set pdfPosix to item 3 of argv
	set hasDocxOut to ((count of argv) >= 4)
	if hasDocxOut then
		set docxOutHfs to (POSIX file (item 4 of argv)) as text
	end if

	set origHfs to (POSIX file origPosix) as text
	set pdfHfs to (POSIX file pdfPosix) as text

	tell application "Microsoft Word"
		activate
		set origDoc to open file name origHfs add to recent files false
		delay 0.2
		compare origDoc path revPosix target compare target new detect format changes false ignore all comparison warnings true add to recent files false
		delay 0.4
		set cmpDoc to active document

		-- Afficher toutes les suppressions en barré rouge directement dans le texte
		try
			set revisions mode of view of active window to in line revisions
		end try

		-- 1 seul appel instantané (sans boucle AppleEvent sur chaque révision)
		set totalRevs to count of revisions of cmpDoc

		if hasDocxOut then
			save as cmpDoc file name docxOutHfs file format format document add to recent files false
			delay 0.3
		end if

		-- Export PDF annoté (corrections visibles en rouge dans le texte)
		save as cmpDoc file name pdfHfs file format format PDF
		delay 0.2

		try
			close cmpDoc saving no
		end try
		try
			close origDoc saving no
		end try
	end tell

	return (totalRevs as text)
end run
