export interface Option {
  value: string
  label: string
}

function OptionItems({ options }: { options: readonly Option[] }) {
  return options.map((option) => (
    <option key={option.value} value={option.value}>
      {option.label}
    </option>
  ))
}

/** One filter of a list. With `own` options, those come first in a group of their own. */
export function FilterSelect({
  label,
  value = '',
  options,
  own = [],
  onChange,
}: {
  label: string
  value?: string
  options: readonly Option[]
  own?: readonly Option[]
  onChange: (value: string) => void
}) {
  return (
    <label className="flex flex-col gap-1 text-xs">
      {label}
      <select
        className="bg-background h-8 rounded-md border px-2 text-sm"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        <option value="">Any</option>
        {own.length > 0 ? (
          <>
            <optgroup label="In your profile">
              <OptionItems options={own} />
            </optgroup>
            <optgroup label="More">
              <OptionItems options={options} />
            </optgroup>
          </>
        ) : (
          <OptionItems options={options} />
        )}
        {/* A value from a link that is not an option is still shown as selected. */}
        {value && ![...own, ...options].some((option) => option.value === value) && (
          <option value={value}>{value}</option>
        )}
      </select>
    </label>
  )
}
