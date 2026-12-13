import { useEffect, useId, useState, type KeyboardEvent } from 'react';
import { searchAirports, type Airport } from './api';
import type { Messages } from './i18n';

interface Props {
  label: string;
  selected: Airport | null;
  onSelect: (airport: Airport | null) => void;
  placeholder: string;
  t: Messages;
}

export default function AirportPicker({
  label,
  selected,
  onSelect,
  placeholder,
  t,
}: Props) {
  const id = useId();
  const listId = `${id}-list`;
  const [query, setQuery] = useState('');
  const [options, setOptions] = useState<Airport[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);

  useEffect(() => {
    const text = query.trim();
    if (!open || text.length === 0) {
      setOptions([]);
      return;
    }
    let cancelled = false;
    const timer = setTimeout(() => {
      searchAirports(text)
        .then((results) => {
          if (cancelled) return;
          setOptions(results);
          setActive(-1);
        })
        .catch(() => {
          if (!cancelled) setOptions([]);
        });
    }, 200);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [query, open]);

  function choose(airport: Airport) {
    onSelect(airport);
    setQuery('');
    setOptions([]);
    setOpen(false);
    setActive(-1);
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setOpen(true);
      setActive((current) => Math.min(current + 1, options.length - 1));
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActive((current) => Math.max(current - 1, 0));
    } else if (event.key === 'Enter' && open && active >= 0) {
      event.preventDefault();
      const airport = options[active];
      if (airport) choose(airport);
    } else if (event.key === 'Escape') {
      setOpen(false);
      setActive(-1);
    }
  }

  const value = open
    ? query
    : selected
      ? `${selected.city} (${selected.iata_code})`
      : query;

  return (
    <div className="field">
      <label htmlFor={`${id}-input`}>{label}</label>
      <input
        id={`${id}-input`}
        className="control"
        role="combobox"
        aria-label={label}
        aria-autocomplete="list"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={
          active >= 0 ? `${id}-option-${active}` : undefined
        }
        autoComplete="off"
        placeholder={placeholder}
        value={value}
        onChange={(event) => {
          setQuery(event.target.value);
          setOpen(true);
          onSelect(null);
        }}
        onFocus={() => {
          setOpen(true);
          setQuery('');
        }}
        onBlur={() => setOpen(false)}
        onKeyDown={onKeyDown}
      />
      {open && options.length > 0 && (
        <ul
          className="listbox"
          id={listId}
          role="listbox"
          aria-label={t.results}
        >
          {options.map((airport, index) => (
            <li
              key={airport.id}
              id={`${id}-option-${index}`}
              role="option"
              aria-selected={index === active}
              className={index === active ? 'option active' : 'option'}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => choose(airport)}
            >
              <span>
                {airport.city} ({airport.iata_code})
              </span>
              <span className="muted">
                {airport.name}, {airport.country}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
