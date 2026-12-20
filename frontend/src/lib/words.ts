// A code-style key ("customer_file", "point_to_point") as plain words ("Customer file", "Point to point"), for the
// few places that show a key the settings hold and the locales do not name.
export function words(key: string): string {
  if (!/^[a-z0-9]+(?:_[a-z0-9]+)+$|^[a-z][a-z0-9]*$/.test(key))
    return key
  const text = key.replace(/_/g, ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}
