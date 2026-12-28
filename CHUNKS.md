# Optional checks for local CT chunks

Zarr can return an array's fill value for a chunk that was never copied. A
successful read or even nine agreeing votes cannot certify that the sampled CT
was present. In the synthetic test below, removing one small corner of the
ninth crop still gives nine reverse votes with the ordinary NumPy estimator.
With `--require-chunks`, the same missing file stops the entire patch.

## Use on a partial copy

Choose a trusted, stationary local snapshot. With the optional integration
installed, run either command in the Lamina directory.

```sh
python orient_mesh.py scan.zarr/0 patch.tifxyz direction.json --um 9.362 --require-chunks
python render_patch.py scan.zarr/0 patch.tifxyz layers --um 9.362 --pixels-per-cell 8 --require-chunks
```

For a group with scale metadata use `scan.zarr --level 0` and omit `--um`.
Use an appropriate mesh sampling density for your patch. The flag also works
with the optional native estimator because the check runs before prediction.

* Each requested crop is checked before reading its payload. The renderer
  repeats this check before gathering the crops for interpolation. No other
  parts of the scan are required.
* A missing, empty, unreadable or linked chunk stops both commands with
  `abstain missing_chunk`, the relative key and exit status 3. No new JSON,
  directory or TIFF is created. Restore the original chunk and retry.
* Weak texture in a complete input retains the usual behaviour.
  `orient_mesh.py` can write an abstention report. An abstaining
  `render_patch.py` exits with status 3 without creating a stack.
* Omit the flag for intentionally sparse arrays. Zarr has no way to tell
  intentional implicit fill apart from a lost file. Explicitly stored chunks
  containing only the fill value pass the file check.

## Scope and limits

Tested with Python 3.12 and zarr-python 3.1.5. The latter reads **both file
formats v2 and v3**. The wrapper uses that library's `AsyncArray` and
`LocalStore` interfaces. Recheck compatibility before changing the library
version. Supported arrays are unsigned 8- or 16-bit CT with three regular
axes, stored directly or at a numeric pyramid level. Both dot and slash key
separators are covered for v2, v3 default and v3 legacy key encoding.
Unsupported layouts such as sharded arrays, remote stores or custom storage
transformers produce an explicit error. The optional module needs no extra
package.

This is a presence check. It cannot certify provenance, detect all corruption,
distinguish prefilled replacement data or secure a live directory against
concurrent modifications. Decoding failures propagate to the caller. Use
trusted metadata and genuinely local paths, including the mesh and output.
The guard rejects explicit remote or UNC source names and links along the
checked data paths. A locally mounted network filesystem may look local.
No network client, downloader or repair procedure is included.

## Offline verification

From this directory with NumPy, Pillow and Zarr available, run

```sh
python -B -m unittest -v test_chunk_guard
```

The unit tests support the sibling source tree or a flat Lamina installation.
They use only synthetic data and exercise file layout, tail boundaries,
intentional sparse fill, ordinary and strict abstentions, both integer widths,
and missing files even between votes and rendering. A complete case compares
the exact report and all 17 layers byte for byte with the original reader.
