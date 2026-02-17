function getPrice() {
  const origin = document.getElementById('origin').value;
  const destination = document.getElementById('destination').value;
  const date = document.getElementById('date').value;

  fetch('/get_price', {
      method: 'POST',
      headers: {
          'Content-Type': 'application/json'
      },
      body: JSON.stringify({
          origin: origin,
          destination: destination,
          depart_date: date
      })
  })
  .then(response => response.json())
  .then(data => {
      const list = document.getElementById('priceList');
      list.innerHTML = "";
      if (data.prices) {
          data.prices.forEach(price => {
              const li = document.createElement('li');
              li.innerText = price;
              list.appendChild(li);
          });
      } else {
          list.innerHTML = "<li>No prices found or API error</li>";
      }
  });
}
